/**
 * Site listings for the About Us tab.
 * Edit ONLY the JOSHUA_SITE object below — index.html renders from this file.
 */
window.JOSHUA_SITE = {
  about: {
    introHtml:
      'We connect researchers, engineers, and partner labs who want robotics software that is modular, reproducible, and practical on real hardware.',
    introFollowHtml:
      'We are based in the San Francisco Bay Area and work with collaborators locally and around the world.',
    affiliationsNote: 'We collaborate with research institutions and industry partners to advance open-source robotics.',
  },

  /**
   * Labs and partners.
   * - image: path under this repo (e.g. assets/images/affiliations/lab.png) or full URL
   * - imageAlt: optional override for the logo alt text (defaults to name)
   * - url / linkLabel: optional website link
   */
  affiliations: [
    {
      name: 'Mind Music Machine (tri-M) Lab',
      description:
        'Interdisciplinary HCI & HRI research at Virginia Tech — Grado Department of Industrial and Systems Engineering.',
      image: 'assets/images/affiliations/trim-lab.png',
      imageAlt: 'Mind Music Machine (tri-M) Lab logo',
      url: 'https://trim.ise.vt.edu/index.html',
      linkLabel: 'Lab website',
    },
  ],
};

(function () {
  function escapeHtml(text) {
    var div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  function affiliationImageHtml(aff) {
    if (!aff.image) return '';
    var alt = aff.imageAlt || aff.name + ' logo';
    var img =
      '<img class="affiliation-logo" src="' +
      escapeHtml(aff.image) +
      '" alt="' +
      escapeHtml(alt) +
      '" width="160" height="80" loading="lazy">';
    if (aff.url && aff.url !== '#') {
      return (
        '<a class="affiliation-logo-link" href="' +
        escapeHtml(aff.url) +
        '" target="_blank" rel="noopener noreferrer">' +
        img +
        '</a>'
      );
    }
    return '<div class="affiliation-logo-wrap">' + img + '</div>';
  }

  function renderAffiliations(container, list) {
    if (!list.length) {
      container.innerHTML = '<p class="panel-note">No partners listed.</p>';
      return;
    }
    container.innerHTML = list
      .map(function (aff) {
        var link =
          aff.url && aff.url !== '#'
            ? '<a href="' +
              escapeHtml(aff.url) +
              '" target="_blank" rel="noopener noreferrer">' +
              escapeHtml(aff.linkLabel || 'Website') +
              '</a>'
            : '';
        return (
          '<li class="affiliation-card">' +
          affiliationImageHtml(aff) +
          '<div class="affiliation-body">' +
          '<h3>' +
          escapeHtml(aff.name) +
          '</h3>' +
          '<p>' +
          escapeHtml(aff.description) +
          '</p>' +
          link +
          '</div></li>'
        );
      })
      .join('');
  }

  function renderAbout() {
    var data = window.JOSHUA_SITE;
    if (!data) return;

    var intro = document.getElementById('about-intro');
    if (intro && data.about.introHtml) intro.innerHTML = data.about.introHtml;

    var introFollow = document.getElementById('about-intro-follow');
    if (introFollow) {
      if (data.about.introFollowHtml) {
        introFollow.innerHTML = data.about.introFollowHtml;
        introFollow.hidden = false;
      } else {
        introFollow.innerHTML = '';
        introFollow.hidden = true;
      }
    }

    var affiliationsNote = document.getElementById('about-affiliations-note');
    if (affiliationsNote) {
      affiliationsNote.textContent = data.about.affiliationsNote || '';
      affiliationsNote.hidden = !data.about.affiliationsNote;
    }

    renderAffiliations(document.getElementById('affiliations-list'), data.affiliations || []);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', renderAbout);
  } else {
    renderAbout();
  }
})();
