(() => {
  'use strict';
  if (window.top !== window || typeof HTMLDialogElement === 'undefined') return;

  const storageKey = 'mou-site-update-2.3.8';

  function localDay() {
    const now = new Date();
    return `${now.getFullYear()}-${now.getMonth() + 1}-${now.getDate()}`;
  }

  function wasShown(day) {
    try {
      return localStorage.getItem(storageKey) === day;
    } catch {
      return false;
    }
  }

  function showAnnouncement() {
    if (document.visibilityState !== 'visible') return;
    document.removeEventListener('visibilitychange', showWhenVisible);

    const day = localDay();
    if (wasShown(day) || document.querySelector('dialog[open]')) return;

    const english = document.documentElement.lang === 'en';
    const copy = english ? {
      title: 'Tax Simulator Update',
      platforms: 'Android and iOS',
      version: 'The demo now follows the design of 个人税费 2.3.8.',
      features: [
        'Now matches the official app’s red New Year’s Day theme',
        'Now supports the latest 2027 version',
      ],
      note: 'Independent educational demo.',
      close: 'Close announcement',
      confirm: 'Got it',
    } : {
      title: '个税 App 更新公告',
      platforms: '安卓与 iOS 同步更新',
      version: '已适配「个人税费」2.3.8 版界面。',
      features: [
        '已适配官方元旦主题红色',
        '已适配最新2027版本',
      ],
      note: '本应用为非官方教学演示。',
      close: '关闭公告',
      confirm: '知道了',
    };

    const dialog = document.createElement('dialog');
    dialog.className = 'site-announcement';
    dialog.setAttribute('aria-labelledby', 'siteAnnouncementTitle');
    dialog.innerHTML = `
      <form method="dialog">
        <div class="site-announcement-header">
          <h2 id="siteAnnouncementTitle">${copy.title}</h2>
          <button class="site-announcement-close" type="submit" aria-label="${copy.close}">×</button>
        </div>
        <div class="site-announcement-content">
          <ul>
            <li><strong>${copy.platforms}</strong><p class="site-announcement-version">${copy.version}</p></li>
            ${copy.features.map(feature => `<li class="site-announcement-feature"><strong>${feature}</strong></li>`).join('')}
          </ul>
          <p class="site-announcement-note">${copy.note}</p>
          <button class="site-announcement-confirm" type="submit" autofocus>${copy.confirm}</button>
        </div>
      </form>`;
    dialog.addEventListener('click', event => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener('close', () => dialog.remove(), { once: true });
    document.body.append(dialog);
    dialog.showModal();

    try {
      localStorage.setItem(storageKey, day);
    } catch {
      // 浏览器禁用本地存储时仍可关闭公告
    }
  }

  function showWhenVisible() {
    if (document.visibilityState !== 'visible') return;
    // 同一浏览器的多个标签页只展示一次
    if (navigator.locks) navigator.locks.request(storageKey, showAnnouncement).catch(showAnnouncement);
    else showAnnouncement();
  }

  if (wasShown(localDay())) return;
  const stylesheet = document.createElement('link');
  stylesheet.rel = 'stylesheet';
  stylesheet.href = new URL('site-announcement.css', document.currentScript.src).href;
  stylesheet.addEventListener('load', () => {
    document.addEventListener('visibilitychange', showWhenVisible);
    showWhenVisible();
  }, { once: true });
  document.head.append(stylesheet);
})();
