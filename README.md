# Victor Soto — personal website

A small, static personal website inspired by the typography and composition of [pierre.computer](https://pierre.computer/). Original HTML and CSS; no framework, dependencies, analytics, or build step.

## Preview

```sh
python3 -m http.server 4173 --bind 127.0.0.1
```

Open http://127.0.0.1:4173. Content is in `index.html`; appearance is in `style.css`. The site follows the device's light/dark setting, with a charcoal background and muted warm-gray text in dark mode. Reduced-motion preferences disable the cursor animation.

## Publishing

1. Create the public GitHub repository `victorsotofr/victorsotofr.github.io` and push these files to `main`.
2. In the repository's **Settings → Pages**, choose **Deploy from a branch**, then **main / (root)** and save.
3. Wait for the Pages deployment to complete and check https://victorsotofr.github.io/.

`.nojekyll` keeps publication buildless. No custom domain is configured. Future changes publish when pushed to `main`. Preview content and check links before pushing.

The canonical and Open Graph URLs target https://victorsotofr.github.io/. The public site is hosted by GitHub Pages.

## Content notes

Experience titles and dates follow Victor's supplied LinkedIn content and corrections; the résumé supplies short descriptions. Private Admin Office and DataBird show years only. Technical lines describe the relevant product stack, not ownership of every component. Selected projects link only to public repositories; a project's status label (`Ongoing`, `Beta`, `Archived`) follows its repository README.

## Checks

```sh
python3 -m unittest discover tests
```

The tests enforce the invariants in [`STATE_MACHINES.md`](STATE_MACHINES.md). Both files are served by GitHub Pages along with the site.
