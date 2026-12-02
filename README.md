# Joshua AI Robotics Website

One-page site for [joshua-ai-robotics.org](https://joshua-ai-robotics.org) with a framework introduction, AI demo and diagram, followed by GitHub links and a searchable hardware/device-software catalog for [Joshua](https://github.com/Joshua-AI-Robotics/Joshua).

The **About Us** tab introduces the team together, with a Founder note on Hye-Sung Moon’s profile, followed by affiliations. Edit the profiles in [`js/site-content.js`](js/site-content.js).

Team portraits are local, unmodified LinkedIn snapshots. InYong Curtis Chung’s portrait (`assets/images/people/inyong-chung-linkedin.jpg`) and Kangjin Yoon’s portrait (`assets/images/people/kangjin-yoon-linkedin.jpg`) were retrieved on 2026-12-01 from their public [InYong](https://www.linkedin.com/in/inyongc/) and [Kangjin](https://www.linkedin.com/in/kangjin-yoon-595938111/) profiles. DJ Kim’s portrait (`assets/images/people/dj-kim-linkedin.jpg`) was saved on 2026-12-01 from the LinkedIn image URL provided by the site owner. Profiles without a saved portrait show initials; GitHub links do not supply images.

Full documentation lives on GitHub: [Joshua guide and quick start](https://github.com/Joshua-AI-Robotics/Joshua/blob/develop/AGENTS.md#quick-start).

## Integration catalog

The catalog appears at the bottom of Project, below the AI demo, diagram and
GitHub links. A divider and “Joshua in Numbers” introduction explain the counts. `index.html#project`
opens the full overview; `index.html#integrations` jumps to its catalog section.

[AGENTS.md](AGENTS.md) owns the device-addition rule, hardware/software scope,
source mappings, generation, verification and automatic refresh workflow.
Joshua's single-file device catalog supplies hardware status; the website never
maintains a second set of test results or manually edited counts.

The Pages workflow rebuilds from Joshua `develop` on site pushes, manual dispatch
and a six-hour schedule once configured. See the activation requirements in
[AGENTS.md](AGENTS.md#generation-and-automatic-publication).

## Custom domain

The domain is configured via the `CNAME` file (`joshua-ai-robotics.org`).

