# The Developer's Room

A cozy, Japanese-inspired 16-bit pixel-art bedroom rendered as a **pure, zero-JavaScript, animated SVG** for your GitHub profile README. Built on an exact `320×180` integer pixel grid (`shape-rendering="crispEdges"`, scaled `3×` to `960×540`) with custom pixel bitmap typography so every pixel stays razor-sharp across GitHub, macOS, Linux, and Windows.

<div align="center">
  <a href="https://github.com/Lostshayan">
    <img src="./generated/room.svg" alt="The Developer's Room — Lostshayan" width="100%" />
  </a>
</div>

---

## Inside the Room

| Object | What it shows / does |
| --- | --- |
| **Window** | Live weather for **Guwahati, Assam, India** (Open-Meteo, no API key required): temperature, condition label, weather icon, dynamic sky (sunny, clear night with moon & stars + shooting star, drifting clouds, rain with animated drops & sill splashes, thunderstorms with rare lightning, mist/fog, snowfall), swaying *furin* glass wind chime, and potted bonsai. |
| **Computer** | Live GitHub stats for **`Lostshayan`**: username, total public repositories, total contributions, latest public repository, latest commit short SHA & date, mini 23-day contribution heatmap strip, and blinking terminal cursor. |
| **Cat** | Calico/ginger pixel cat sleeping on the patchwork quilt with breathing animation, occasional ear twitch, tail swish, floating pixel `Zzz`, and a periodic wake-up-and-stretch cycle. |
| **Bookshelf** | Your 5 portfolio projects (**Music**, **Verso**, **Lumina**, **ChromaLens**, **Lofify**) rendered as jewel-toned horizontal collector's spines with distinct icons and verified links, plus a lower shelf displaying **`Lostshayan`'s latest public repositories**. |
| **Notice Board** | Pinned index cards (`CSE Student`, `AI/ML Dev`, `Researcher`, `Hackathons`), mini sunset polaroid, and an achievements banner (`4× Hackathon Award Winner` + live GitHub stars). |
| **Coffee Corner** | Retro sage-and-cream espresso machine with blinking ready LED, speckled ceramic mug with animated rising pixel steam, and an articulated brass banker's lamp casting a warm, subtly flickering glow. |

---

## Project Structure

```text
developer-room/
├── assets/
│   ├── fonts/
│   │   └── pixel_font.py        # Crisp 3x5 bitmap font with kerning & truncation
│   └── sprites/
│       └── sprites.py           # Hand-crafted 16-bit pixel sprites
├── cache/
│   ├── github.json              # Cached GitHub API snapshot (no secrets)
│   └── weather.json             # Cached Guwahati weather snapshot (no secrets)
├── config/
│   └── books.json               # Username, location, notice board, and bookshelf config
├── generated/
│   └── room.svg                 # Embeddable animated SVG output
├── src/
│   ├── __init__.py
│   ├── github_data.py           # GitHub REST + GraphQL/HTML contribution fetcher
│   ├── renderer.py              # Integer pixel buffer with 2D-merged RLE SVG paths
│   ├── room_generator.py        # Full scene composer & CLI
│   └── weather.py               # Open-Meteo (default) + optional OpenWeatherMap fetcher
├── .github/
│   └── workflows/
│       └── update-room.yml      # Automated regeneration every 2 hours
├── requirements.txt             # Zero mandatory third-party packages (Python 3.10+ stdlib)
├── test_room.py                 # XML, layer, weather-scene & secret-leak validation
├── README.md
└── .gitignore
```

---

## Local Usage

No `pip install` needed — it runs purely on **Python 3.10+ standard library**.

```bash
# Fetch live Guwahati weather + Lostshayan GitHub stats and regenerate generated/room.svg
python3 src/room_generator.py --force-refresh

# Run offline using cached/fallback data
python3 src/room_generator.py --offline

# Preview different weather scenes
python3 src/room_generator.py --offline --demo-weather rain --output /tmp/room-rain.svg
python3 src/room_generator.py --offline --demo-weather clear-night --output /tmp/room-night.svg
python3 src/room_generator.py --offline --demo-weather thunderstorm --output /tmp/room-storm.svg
python3 src/room_generator.py --offline --demo-weather fog --output /tmp/room-fog.svg
python3 src/room_generator.py --offline --demo-weather cloudy --output /tmp/room-cloudy.svg

# Validate XML, layers, links, all 8 weather scenes, and zero secret leaks
python3 test_room.py
```

---

## Profile README Integration

> **Note on clickable SVG links on GitHub:** GitHub sanitizes raw `<svg>` inside Markdown and serves `<img>` embeds through Camo proxy, which preserves **all CSS animations** cleanly while disabling internal `<a href>` hotspots inside an `<img>`. Keeping the clickable project links right below the room guarantees visitors can jump straight to every repository on both desktop and mobile — while opening `room.svg` directly (or hosting it on GitHub Pages) enables full in-room clickable books and monitor!

Paste this near the top of your `Lostshayan/Lostshayan` profile `README.md`:

```markdown
<div align="center">

<a href="https://github.com/Lostshayan">
  <img src="https://raw.githubusercontent.com/Lostshayan/<YOUR-REPO-NAME>/main/generated/room.svg" alt="The Developer's Room — Lostshayan" width="100%" />
</a>

<sub>
  <b>Bookshelf:</b>
  <a href="https://github.com/Lostshayan/Music-app">Music</a> ·
  <a href="https://github.com/Lostshayan/Literary-canvas">Verso</a> ·
  <a href="https://lumina-eight-indol.vercel.app">Lumina</a> ·
  <a href="https://github.com/Lostshayan/Chroma_lens">ChromaLens</a> ·
  <a href="https://github.com/Lostshayan/chill">Lofify</a>
  &nbsp;|&nbsp;
  <b>Live Repos:</b>
  <a href="https://github.com/Lostshayan/UdyamSetu">UdyamSetu</a> ·
  <a href="https://github.com/Lostshayan/Pokellion">Pokellion</a> ·
  <a href="https://github.com/Lostshayan/SecondBrain">SecondBrain</a>
</sub>

</div>
```

Replace `<YOUR-REPO-NAME>` with the repository where you push this folder (or simply use `./generated/room.svg` if placed directly in your `Lostshayan/Lostshayan` profile repo!).

---

## Bookshelf Repository Resolution

During generation, `src/github_data.py` queries `Lostshayan`'s public repositories and resolves all 5 portfolio projects from [`portfolio/data/portfolioData.js`](../portfolio/data/portfolioData.js) — **it never invents broken URLs**.

Currently verified links (`5/5`):
- **Music** → `https://github.com/Lostshayan/Music-app` *(live: [lostshayan.github.io/Music-app](https://lostshayan.github.io/Music-app/))*
- **Verso** → `https://github.com/Lostshayan/Literary-canvas` *(live: [literary-canvas.vercel.app](https://literary-canvas.vercel.app))*
- **ChromaLens** → `https://github.com/Lostshayan/Chroma_lens` *(live: [chroma-lens-theta.vercel.app](https://chroma-lens-theta.vercel.app/))*
- **Lofify** → `https://github.com/Lostshayan/chill` *(live: [lofify-chi.vercel.app](https://lofify-chi.vercel.app))*
- **Lumina** → `https://lumina-eight-indol.vercel.app` *(live URL from portfolio — `Lostshayan/Lumina` currently returns 404/private on GitHub)*

```json
{
  "name": "Lumina",
  "repo_override": "https://github.com/Lostshayan/Lumina"
}
```

---

## GitHub Actions & Secrets Setup

1. Push `developer-room/` to a GitHub repository (or place the files directly inside your `Lostshayan/Lostshayan` profile repo).
2. In your repository go to **Settings → Actions → General → Workflow permissions** and select **Read and write permissions**.
3. **No API keys are required out of the box!**
   - **Weather** uses [Open-Meteo](https://open-meteo.com/) (free, no key needed).
   - **GitHub API** uses the built-in `${{ secrets.GITHUB_TOKEN }}` automatically injected by GitHub Actions.
4. *(Optional)* If you want to use OpenWeatherMap instead of Open-Meteo, add a repository secret named `OPENWEATHER_API_KEY` under **Settings → Secrets and variables → Actions**. Never commit keys to files.
5. The workflow `.github/workflows/update-room.yml` runs every **2 hours** (and manually via **Actions → Update Developer's Room → Run workflow**). If an API is temporarily unreachable, it safely falls back to `cache/weather.json` and `cache/github.json` so your profile never breaks.

---

## Accessibility & Performance

- Pure SVG + CSS keyframes (**zero JavaScript**).
- Full `@media (prefers-reduced-motion: reduce)` support pauses all animations while keeping the complete scene crisp.
- Integer pixel coordinates with `2D` rectangle merging keep the SVG compact and fast to load.
- `preserveAspectRatio="xMidYMid meet"` keeps proportions clean across desktop and mobile viewports.
