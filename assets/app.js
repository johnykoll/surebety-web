(function () {
  // mobilné menu
  var btn = document.querySelector('.menu-btn');
  if (btn) {
    btn.addEventListener('click', function () {
      var open = document.body.classList.toggle('menu-open');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  // vložené nástroje, ktoré hlásia svoju výšku (simulátor kurzov)
  window.addEventListener('message', function (e) {
    var h = e.data && e.data.surebetyHeight;
    if (e.origin !== 'https://johnykoll.github.io' || !(h > 200 && h < 5000)) return;
    document.querySelectorAll('.tool-frame iframe').forEach(function (f) {
      if (f.contentWindow === e.source) f.style.height = h + 'px';
    });
  });

  // mini surebet kalkulačka na úvode
  var calc = document.querySelector('[data-calc]');
  if (!calc) return;
  var o1 = calc.querySelector('[name=o1]');
  var o2 = calc.querySelector('[name=o2]');
  var s1 = calc.querySelector('[data-s1]');
  var s2 = calc.querySelector('[data-s2]');
  var pay = calc.querySelector('[data-pay]');
  var pct = calc.querySelector('[data-pct]');
  var BANK = 100;
  function num(v) { return parseFloat(String(v).replace(',', '.')); }
  function fmt(v) { return v.toFixed(2).replace('.', ','); }
  function run() {
    var a = num(o1.value), b = num(o2.value);
    if (!(a > 1) || !(b > 1)) { pct.textContent = '–'; return; }
    var inv = 1 / a + 1 / b;
    var x = BANK * (1 / a) / inv, y = BANK * (1 / b) / inv;
    var ret = BANK / inv, p = (1 / inv - 1) * 100;
    s1.textContent = 'vklad ' + fmt(x) + ' €';
    s2.textContent = 'vklad ' + fmt(y) + ' €';
    pay.textContent = 'Vklad 100 € → výplata ~' + fmt(ret) + ' €';
    pct.textContent = (p >= 0 ? '+' : '') + fmt(p) + ' %';
    pct.classList.toggle('neg', p < 0);
  }
  o1.addEventListener('input', run);
  o2.addEventListener('input', run);
  run();
})();
