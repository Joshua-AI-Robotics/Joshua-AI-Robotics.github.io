# Joshua Robotics Website

One-page site for [joshuarobotics.com](https://joshuarobotics.com) with a framework introduction followed by GitHub links and a searchable hardware/device-software catalog for [Joshua](https://github.com/joshuarobotics/Joshua).

The name JOSHUA originally stood for **Joint Open-Source Hub for Universal Automation**.

The **About Us** tab contains the introduction and **Our Partners** section configured in [site-content.js](js/site-content.js).

Full documentation lives on GitHub: [Joshua guide and quick start](https://github.com/joshuarobotics/Joshua/blob/develop/AGENTS.md#quick-start).

## Integration catalog

The catalog appears at the bottom of Project, below the introduction. “Integrated Hardware & Software” shows the two qualified integration counts. `index.html#project`
opens the full overview; `index.html#integrations` jumps to its catalog section.

[AGENTS.md](AGENTS.md) owns the device-addition rule, hardware/software scope,
source mappings, generation, verification and automatic refresh workflow.
Joshua's hardware and nested device-software records supply authoritative status.
Integrated requires verified and validated evidence under Joshua for the recorded
reviewed scope; historical implementation-only records remain candidates. The
website never maintains a second set of test results or manually edited counts.

The Pages workflow rebuilds from Joshua `develop` on site pushes, manual dispatch
and a six-hour schedule once configured. See the activation requirements in
[AGENTS.md](AGENTS.md#generation-and-automatic-publication).

## Custom domain

The public domain is configured in GitHub Pages settings for the Actions deployment. The legacy `joshua-ai-robotics.org` domain redirects to `joshuarobotics.com`; domain and DNS changes are separate from website design updates.

