(function () {
  'use strict';
  const $ = (s) => document.querySelector(s);
  const home = 'https://geshui.moujc.cn/';
  const paths = {
    arrow: 'M4 12h15m-6-6 6 6-6 6',
    up: 'M5 19 19 5M6 5h13v13',
    next: 'm9 5 7 7-7 7',
    prev: 'm15 5-7 7 7 7',
    plus: 'M4 12h16M12 4v16',
    minus: 'M4 12h16',
    close: 'm5 5 14 14M19 5 5 19',
    menu: 'M3 8h18M3 16h18',
    info: 'M22 12A10 10 0 1 1 2 12a10 10 0 1 1 20 0M12 11v5m0-9v.3',
    zoom: 'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
    play: 'M6 4.8a1.1 1.1 0 0 1 1.7-.9l12 7.2a1.05 1.05 0 0 1 0 1.8l-12 7.2a1.1 1.1 0 0 1-1.7-.9z',
    copy: 'M8 8h12v13H8zM4 16H3V3h12v1',
  };
  function ic(name, size = 19) {
    return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="${name === 'play' ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[name]}"/></svg>`;
  }

  const config = window.MOU_PROMO_CONFIG;
  const content = config.promo_content;
  const nav = $('.main-nav').innerHTML;
  const dlg = $('#sheet');
  function escapeText(value) {
    const element = document.createElement('span');
    element.textContent = value;
    return element.innerHTML.replaceAll('"', '&quot;');
  }

  // 付款选择器按品类匹配价格，避免同价服务混淆
  const presentation = [
    {
      id: 'tax',
      full: '个人所得税模拟器',
      hint: '按年度查询，逐月查看收入和已申报税额。',
      term: '支持安卓和 iPhone。一次付费，激活后永久使用，运行时需要联网。',
      desc: '安卓与 iOS · 永久使用',
      assets: ['demo-home.png', 'demo-query.png', 'demo-income.png', 'android-income-detail.png'],
      captions: ['个税首页', '年度查询', '收入纳税明细', '单笔收入详情'],
    },
    {
      id: 'social-insurance',
      full: '社保证明模板',
      hint: '选择地区，填写虚构的参保资料，预览缴费明细的排版。',
      term: '一个激活码对应一个地区模板。首次成功导出后 24 小时内最多 3 个版本，重复下载同一版本不扣次数。',
      desc: '一码限一个地区',
      assets: ['social-insurance-sichuan.png', 'social-insurance-beijing.png'],
      captions: ['四川模板', '北京模板'],
      act: 'zoom:1:0',
    },
    {
      id: 'leave',
      full: '离职证明模板',
      hint: '填写示例姓名、单位与任职日期，预览单页 A4 版式。',
      term: '一个激活码对应一份证明。首次成功导出后 24 小时内最多 3 个版本，同一版本可重复下载。',
      desc: '在线预览，导出 PDF',
      assets: ['leave-certificate-preview.png'],
      captions: ['离职证明样张'],
      act: 'zoom:2:0',
    },
    {
      id: 'image-editing',
      full: '图片处理',
      hint: '支持图片裁剪、排版、清晰度调整、调色与隐私打码。',
      term: '先联系 QQ 说明用途与修改范围，确认需求后再付款。请先遮挡无关的个人信息。',
    },
    {
      id: 'grand-slam',
      full: '大满贯套餐',
      hint: '包含个税 App、一个地区的社保证明和一份离职证明。',
      term: '不含图片处理。个税 App 激活后永久使用，两类文档分别按各自的授权规则导出。',
      desc: '个税 App ＋ 社保证明 ＋ 离职证明',
    },
  ];
  const products = presentation.map((view) => {
    const product = content.products.find((p) => p.id === view.id);
    return {
      ...view,
      name: product.kind === 'bundle' ? view.full : escapeText(product.title),
      desc: view.desc || escapeText(product.description),
      price: product.price_cny,
      url: product.action_url && escapeText(product.action_url),
      paymentNote: escapeText(product.payment_note),
      requiresSocialPreview: product.requires_social_preview,
      enabled: product.enabled !== false,
    };
  });
  const items = products.slice(0, 4);
  const act = (cmd, txt, cls = '', label = '') =>
    `<button class="${cls}" data-act="${cmd}" ${label ? 'aria-label="' + label + '"' : ''}>${txt}</button>`;
  const link = (to, txt, cls = '') =>
    `<a class="${cls}" href="${to}" target="_blank" rel="noopener noreferrer">${txt}</a>`;
  const price = (p) => `<strong class="price"><small>¥</small>${p.price}</strong>`;
  const notice = `<div class="note">${ic('info', 15)}非官方教学演示，使用虚构资料，不连接真实税务系统</div>`;
  // 产品封面和大图复用截图区的带版本地址
  function imageSrc(file) {
    const path = 'images/' + file;
    const shot = config.phone_images.find((entry) => entry.image_url.split('?')[0] === path);
    return escapeText(shot?.image_url || path);
  }

  function paperPhone(n) {
    return `<span class="phone"><img src="${imageSrc(items[0].assets[n])}" alt="${items[0].captions[n]}演示"></span>`;
  }
  // 产品封面直接引用演示界面和文档样张
  function productArt(i) {
    const contents = [
      paperPhone(2),
      '<img class="page sample-table" src="images/social-insurance-sichuan.png" alt="">',
      '<img class="page sample-letter" src="images/leave-certificate-preview.png" alt="">',
      '<img class="edit-sample" src="assets/promo/image-editing-cover.svg" alt="">',
    ];
    return `<span aria-hidden="true" class="art">${contents[i]}</span>`;
  }
  // 首页和弹窗共用同一份商品价格
  function paymentButton(i, cls = 'pay-button', text = '扫码付款') {
    const id = products[i].id;
    return `<button type="button" class="${cls}" aria-haspopup="dialog" data-act="pay:${i}" data-payment="${id}" aria-label="${products[i].name}扫码付款">${text}</button>`;
  }
  function entry(i, cls = 'tool-entry') {
    const p = products[i];
    if (p.url) return link(p.url, '打开工具' + ic('up', 14), cls);
    if (p.id === 'tax') return act('download', '下载' + ic('up', 14), cls, '下载个税 App');
    return act(
      'contact:3',
      '<span>咨询<span class="image-label">图片处理</span></span>' + ic('up', 14),
      cls,
      '咨询图片处理',
    );
  }
  function productTile(p, i) {
    return `<article class="tool t${i}" id="${p.id === 'leave' ? 'leave-certificate' : p.id}" data-product-id="${p.id}">
  <button class="tile-face" data-act="detail:${i}" aria-haspopup="dialog" aria-label="查看${p.name}详情">
   ${productArt(i)}
   <span class="tool-info">
    <span class="tool-meta"><b>${p.name}${ic('next', 15)}</b>${price(p)}</span>
    <span class="desc">${p.desc}</span>
   </span>
  </button>
  <div class="tile-actions">${entry(i)}${paymentButton(i)}</div>
 </article>`;
  }
  function offer() {
    const bundleProduct = products[4];
    const sum = items.slice(0, 3).reduce((amount, p) => amount + p.price, 0);
    return `<article class="bundle offer" id="grand-slam" data-product-id="grand-slam">
  <button class="offer-copy" data-act="detail:4" aria-haspopup="dialog" aria-label="查看大满贯套餐详情">
   <span class="offer-title"><b>${bundleProduct.name}</b><span class="saving">省 ¥${sum - bundleProduct.price}</span>${ic('next', 17)}</span>
   <span class="contents">${bundleProduct.desc}</span>
  </button>
  <span class="offer-cost">${price(bundleProduct)}<span class="original">单买共 ¥${sum}</span></span>
  ${paymentButton(4, 'offer-action', '扫码付款' + ic('arrow', 18))}
 </article>`;
  }
  function qqLink() {
    return link(
      'https://wpa.qq.com/msgrd?v=3&uin=2430239942&site=qq&menu=yes',
      '打开 QQ' + ic('up', 15),
      'btn secondary',
    );
  }
  function contactDialog(image) {
    const help = image
      ? `${products[3].desc}。请先发送已遮挡个人敏感信息的原图，说明处理要求，确认后再付款。`
      : '咨询个税 App 时，请说明手机型号和系统版本。咨询文档工具时，请说明地区或模板。';
    popup(
      image ? '咨询图片处理' : '联系我们',
      `<div class="bodycopy"><div class="cost"><b>QQ 2430239942</b></div>
  <p>${help}</p><p>请勿发送真实身份证号、纳税记录或登录密码。</p>
  <div class="actions">${act('copy', '复制 QQ 号码', 'btn primary')}${qqLink()}</div>
  ${image ? paymentButton(3, 'text-action contact-pay', `已确认需求，扫码付款 ¥${products[3].price} ${ic('arrow')}`) : ''}
 </div>`,
    );
  }
  function afterPayment(i) {
    const p = products[i];
    popup(
      '付款后联系 QQ',
      `<div class="bodycopy">
  <div class="cost"><b>QQ 2430239942</b></div>
  <p>请发送付款截图并注明「${p.name} · ${p.price} 元」。截图请遮挡无关的个人信息。</p>
  <div class="actions">${act('copy', '复制 QQ 号码', 'btn primary')}${qqLink()}</div>
  ${paymentButton(i, 'text-action contact-pay', '返回付款详情')}
 </div>`,
    );
  }
  function downloadNotice() {
    popup(
      '本应用需激活码使用',
      `<div class="bodycopy">
  <p>支持安卓手机和 iPhone，需联网激活，<strong>不支持试用</strong>。激活码和安装说明请联系 QQ 获取。</p>
  <div class="inline-links">${link(home + 'customer-cases.html', '查看客户案例' + ic('up', 15))}${act('guide', '安装指南' + ic('arrow', 15))}</div>
  <div class="cost"><b>QQ 2430239942</b>${act('copy', ic('copy', 16) + '复制 QQ 号码', 'text-action')}</div>
  <div class="actions">${paymentButton(0, 'btn primary')}${act('contact', '联系 QQ', 'btn secondary')}</div>
 </div>`,
    );
  }
  function previewReminder(p) {
    if (!p.requiresSocialPreview) return '';
    return `<div class="preview-note">
  <strong>付款前请先预览社保证明</strong>
  <p>在工具里选择地区，确认地区和样式符合需求后再付款。</p>
  <div class="inline-links">${link(products[1].url, '预览社保证明' + ic('up', 14))}
   ${p.id === 'grand-slam' ? act('detail:4', '查看套餐详情' + ic('arrow', 15)) : ''}
  </div>
 </div>`;
  }
  function salesDetail(i) {
    const p = products[i];
    const secondary = i === 4 ? act('contact', '联系 QQ', 'btn secondary') : entry(i, 'btn secondary');
    const samples =
      i === 0
        ? act('video', ic('play', 14) + '观看演示', 'text-action')
        : p.url
          ? act(p.act, ic('zoom', 16) + '预览样张', 'text-action')
          : '';
    const extra =
      i === 4
        ? `<div class="inline-links">${link(products[1].url, '打开社保工具' + ic('up', 14))}${link(products[2].url, '打开离职工具' + ic('up', 14))}</div>`
        : '';
    popup(
      p.full,
      `<div class="bodycopy">
   <div class="cost">${price(p)}<span>${p.desc}</span></div>
   <p>${p.hint}</p>${samples}${extra}
   <h3>使用说明</h3><p>${p.term}</p>
   ${p.requiresSocialPreview ? '<p>请先在社保工具内确认所需地区和样式，再付款。</p>' : ''}
   <div class="actions detail-actions">${secondary}${paymentButton(i, 'btn primary')}</div>
   ${notice}
 </div>`,
      'sales-detail',
    );
  }
  function paymentPanel(i) {
    const p = products[i];
    const options = products
      .map((item, n) =>
        !item.enabled
          ? ''
          : `<button class="payment-option" data-act="pick:${n}" data-payment-choice="${item.id}" aria-pressed="${n === i}">
  <span>${item.name}</span><strong>¥${item.price}</strong>
 </button>`,
      )
      .join('');
    const info =
      p.id === 'image-editing'
        ? `<div class="preview-note"><strong>${p.desc}</strong><p>请先联系 QQ 说明需求，原图请遮挡敏感信息。</p>${act('contact:3', '咨询图片处理' + ic('arrow', 15), 'text-action')}</div>`
        : previewReminder(p);
    return `<div class="checkout" data-selected-product="${p.id}">
  <div class="choices" role="group" aria-label="选择付款品类">${options}</div>
  <div class="checkout-main">
   <div class="sale-summary" aria-live="polite"><strong>${p.name}</strong>${price(p)}</div>
   ${info}
   <div class="code-area">
    <figure>
     <img src="assets/promo/payment-qr.png" width="688" height="688" alt="${p.name}支付宝收款码，付款金额 ${p.price} 元">
     <figcaption>支付宝扫一扫 · 可长按保存</figcaption>
    </figure>
    <div class="pay-tips">
     <h3>请核对品类和金额</h3>
     <p>扫码后请按上方金额付款。支持信用卡、花呗，具体以支付宝收银台显示为准。</p>
     <a class="save-qr" href="assets/promo/payment-qr.png" download="灵活就业指导-支付宝收款码.png">保存收款码 ↓</a>
    </div>
   </div>
   <p class="terms">${p.paymentNote || p.term}</p>
  </div>
  <div class="after-pay">
   <div><b>付款后请联系 QQ 2430239942</b><span>发送付款截图，注明所购品类</span></div>
   ${act('copy', '复制 QQ', 'copy-qq')}${act('paid:' + i, '联系 QQ', 'pay-button')}
  </div>

 </div>`;
  }
  function showPayment(i, switching = false) {
    if (!products[i]?.enabled) return;
    popup('支付宝扫码付款', paymentPanel(i), 'payment-dialog');
    if (switching) dlg.querySelector('[aria-pressed="true"]').focus({ preventScroll: true });
  }

  const faqs = [
    [
      '可以查询本人的真实纳税记录吗？',
      '不可以。这里使用虚构资料演示界面和操作，不接入税务系统。申报、退税或查询个人纳税记录，请使用官方渠道。',
    ],
    [
      '个税 App 支持哪些设备？',
      '支持安卓手机与 iPhone。两种设备的安装方式不同，都需要联网激活。购买前可以先观看对应设备的操作录屏。',
    ],
    [
      '社保证明和离职证明的导出次数怎么算？',
      '社保证明的激活码限一个地区，离职证明的激活码限一份证明。首次成功导出后的 24 小时内最多可导出 3 个版本，相同版本重复下载不扣次数。',
    ],
    [
      '购买前可以先看哪些内容？',
      '可以观看安卓与 iOS 的演示录屏、放大界面截图，或预览带水印的文档样张。个税 App 暂不提供试用。',
    ],
  ];
  faqs.push(
    [
      '各品类的价格是多少？',
      products
        .filter((p) => p.enabled)
        .map((p) => p.name + ' ' + p.price + ' 元')
        .join('，') + '。套餐包含个税 App、社保证明和离职证明。',
    ],
    [
      '付款支持信用卡和花呗吗？',
      '使用支付宝扫码付款，支持信用卡、花呗，具体可用方式以支付宝收银台显示为准。',
    ],
    [
      '付款后如何获取激活码？',
      '请联系 QQ 2430239942，发送付款截图并注明购买的品类。个税 App 请同时说明使用安卓手机还是 iPhone。',
    ],
    [
      '图片处理如何确认需求？',
      `${products[3].desc}，价格为 ${products[3].price} 元。请先遮挡原图中的敏感信息，联系 QQ 2430239942 说明修改要求，确认后再付款。`,
    ],
  );

  const usage = content.faqs.find((entry) => entry.question === '注意事项');
  if (usage?.points) faqs.unshift([usage.question, usage.points.map(escapeText).join('<br>')]);

  // 收入明细有两张相同的图片，只显示一份
  const galleryShots = config.phone_images
    .filter((shot) => shot.image_url.split('?')[0] !== 'images/android-income-list.png')
    .map((shot) => [escapeText(shot.title), escapeText(shot.image_url)]);

  function renderHome() {
    const cards = items.map((p, i) => (p.enabled ? productTile(p, i) : '')).join('');
    $('#productGrid').innerHTML = `<div class="grid">${cards}</div>${products[4].enabled ? offer() : ''}`;
    const thumbs = galleryShots.map(([title, file], i) =>
      act(
        'gallery:' + i,
        `<span class="thumb"><img loading="lazy" decoding="async" src="${file}" alt="${title}"><span>${ic('zoom', 16)}</span></span><span class="shot-title">${title}</span>`,
        'shot',
        '放大' + title,
      ),
    );

    $('#screenshotGrid').innerHTML = thumbs.join('');
    $('#faqList').innerHTML = faqs
      .map(([q, a]) => `<details><summary>${q}${ic('plus', 20)}</summary><p>${a}</p></details>`)
      .join('');
    bindRecordings();
  }
  function bindRecordings() {
    const players = [...document.querySelectorAll('#demo video')];
    for (const player of players) {
      const figure = player.closest('figure');
      const button = figure.querySelector('.play-inline');
      const label = figure.querySelector('h3').textContent;
      function sync() {
        const state = player.ended ? '重新播放' : player.paused ? '播放' : '暂停';
        const glyph = player.paused
          ? ic('play', 14)
          : '<svg width="14" height="14" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><rect x="3" y="2" width="3" height="12" rx="1"/><rect x="10" y="2" width="3" height="12" rx="1"/></svg>';
        button.innerHTML = glyph + state + (player.ended ? '' : '录屏');
        button.setAttribute('aria-label', state + label);
      }
      player.addEventListener('play', () => {
        for (const other of players) if (other !== player) other.pause();
        sync();
      });
      player.addEventListener('pause', sync);
      player.addEventListener('ended', sync);
      player.addEventListener('error', () => {
        button.textContent = '重新加载';
        button.setAttribute('aria-label', '重新加载' + label);
      });
    }
  }
  function openShot(i) {
    const n = galleryShots.length;
    const [title, file] = galleryShots[i];
    popup(
      title,
      `<div class="picture"><img src="${file}" alt="${title}"></div>
 <div class="viewer-foot">${act('gallery:' + ((i + n - 1) % n), ic('prev'), 'round', '上一张')}
 <span>${i + 1} / ${n}　·　非官方教学演示</span>
 ${act('gallery:' + ((i + 1) % n), ic('next'), 'round', '下一张')}</div>`,
      'viewer shot-viewer',
    );
    dlg.dataset.shot = i;
  }
  document.addEventListener('keydown', (event) => {
    if (!dlg.open || !dlg.classList.contains('shot-viewer')) return;
    const delta = event.key === 'ArrowRight' ? 1 : event.key === 'ArrowLeft' ? -1 : 0;
    if (!delta) return;
    event.preventDefault();
    const n = galleryShots.length;
    openShot((Number(dlg.dataset.shot) + delta + n) % n);
  });

  function hide() {
    dlg.close();
    dlg.replaceChildren();
    document.body.style.overflow = '';
  }
  function popup(title, content, cls = '') {
    document.querySelectorAll('#demo video').forEach((video) => video.pause());
    const opened = dlg.open;
    dlg.className = cls;
    dlg.innerHTML = `<div class="bar"><h2 id="title">${title}</h2>${act('close', ic('close', 20), 'round', '关闭')}</div>${content}`;
    if (!opened) dlg.showModal();
    document.body.style.overflow = 'hidden';
    dlg.scrollTop = 0;
    dlg.querySelector('button').focus({ preventScroll: true });
  }
  function zoom(i, s) {
    const p = products[i],
      n = p.assets.length;
    popup(
      p.captions[s],
      `<div class="picture"><img src="${imageSrc(p.assets[s])}" alt="${p.captions[s]}"></div><div class="viewer-foot">${n > 1 ? act('zoom:' + i + ':' + ((s + n - 1) % n), ic('prev'), 'round', '上一张') : ''}<span>非官方演示 · 虚构资料</span>${n > 1 ? act('zoom:' + i + ':' + ((s + 1) % n), ic('next'), 'round', '下一张') : ''}</div>`,
      'viewer',
    );
  }
  document.addEventListener('click', async (e) => {
    const button = e.target.closest('[data-act]');
    if (!button) {
      if (e.target === dlg) {
        const r = dlg.getBoundingClientRect();
        if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) hide();
      }
      if (dlg.open && e.target.closest('a[href^="#"]')) hide();
      return;
    }
    const [cmd, idx = '0', num = '0'] = button.dataset.act.split(':'),
      i = Number(idx);
    switch (cmd) {
      case 'close':
        hide();
        break;
      case 'detail':
        salesDetail(i);
        break;
      case 'pay':
        showPayment(i);
        break;
      case 'pick':
        showPayment(i, true);
        break;
      case 'download':
        downloadNotice();
        break;
      case 'paid':
        afterPayment(i);
        break;
      case 'menu':
        popup('导航', `<nav class="mobile-links">${nav}<a href="#guide">购买与使用</a></nav>`);
        break;
      case 'guide':
        popup(
          '安装与使用',
          `<div class="bodycopy"><h3>安卓手机</h3><p>联系获取安装说明与激活码，安装 APK 后联网激活。更新时请覆盖安装，卸载可能丢失本地资料。</p><h3>iPhone</h3><p>通过 Safari 打开安装页，按引导完成安装。首次打开需要输入激活码。</p><h3>文档工具</h3><p>浏览器内可直接预览模板。导出前请确认地区和版式。</p><div class="actions">${link(home + 'install_guide.html', '官网安装指南' + ic('up', 15), 'btn primary')}${act('contact', '联系咨询', 'btn secondary')}</div></div>`,
        );
        break;
      case 'video':
        if (dlg.open) hide();
        $('#demo').scrollIntoView();
        $('#demo video').focus({ preventScroll: true });

        break;
      case 'fullscreen': {
        const player = button.closest('figure').querySelector('video');
        try {
          if (player.requestFullscreen && document.fullscreenEnabled) await player.requestFullscreen();
          else if (player.webkitEnterFullscreen) player.webkitEnterFullscreen();
          else player.focus();
        } catch {
          player.focus();
        }
        break;
      }
      case 'recording': {
        const player = button.closest('figure').querySelector('video');
        if (player.error) player.load();
        if (player.paused) {
          try {
            await player.play();
          } catch {
            player.focus();
          }
        } else player.pause();
        break;
      }
      case 'gallery':
        openShot(i);
        break;
      case 'zoom':
        zoom(i, Number(num));
        break;
      case 'contact':
        contactDialog(i === 3);
        break;
      case 'copy':
        try {
          await navigator.clipboard.writeText('2430239942');
          button.textContent = '已复制';
        } catch {
          button.textContent = '请长按号码复制';
        }
        break;
    }
  });
  dlg.addEventListener('cancel', (e) => {
    e.preventDefault();
    hide();
  });

  renderHome();
})();
