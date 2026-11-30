# surebety-web

Nový web [surebety.blog](https://surebety.blog) v štýle „Terminál“ (tmavý, zelený akcent).

- `build.py` stiahne stránky, články a kategórie z WordPress.com (verejné REST API) a zostaví statický web do `_site/`.
- `assets/` – štýly, JavaScript (mobilné menu, mini surebet kalkulačka na úvode), favicon.
- `.github/workflows/pages.yml` – pri každej zmene a denne ráno web zostaví a nasadí na GitHub Pages.

Skúšobná verzia: https://johnykoll.github.io/surebety-web/ (noindex, aby sa nebila s ostrým webom).

Lokálny test bez internetu: `python tests/make_fixtures.py && python build.py --fixtures tests/fixtures`
