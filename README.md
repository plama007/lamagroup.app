# lamagroup.app

The LAMA GROUP LLC site: the company page at `/`, and a folder for each app without a domain of its own
(`/examen-contratista/`). GitHub Pages serves `main:/docs`.

    python3 build.py --check   # rebuild docs/ (copies each hosted app's built site in), then check
    git add -A && git commit && git push   # deploys

To add an app, see the docstring at the top of `build.py`.
