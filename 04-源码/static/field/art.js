/* ==========================================================================
   青禾牧场 · 图标与原创 SVG 插画
   所有牧场、鸡群、农舍均为手写 SVG，无外部图片依赖
   ========================================================================== */
(function () {
  'use strict';

  /* ------------------------------------------------------------------------
     线性图标（24 × 24，描边风格）
     ------------------------------------------------------------------------ */
  const ICONS = {
    grid: '<rect x="3" y="3" width="7.5" height="7.5" rx="1.4"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.4"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.4"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.4"/>',
    map: '<path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Z"/><path d="M9 4v14M15 6v14"/>',
    scan: '<path d="M4 8V5.5A1.5 1.5 0 0 1 5.5 4H8M16 4h2.5A1.5 1.5 0 0 1 20 5.5V8M20 16v2.5a1.5 1.5 0 0 1-1.5 1.5H16M8 20H5.5A1.5 1.5 0 0 1 4 18.5V16"/><path d="M4 12h16"/><path d="M9 8.5h6"/>',
    list: '<path d="M8.5 6h12M8.5 12h12M8.5 18h12"/><circle cx="4" cy="6" r="1.1" fill="currentColor" stroke="none"/><circle cx="4" cy="12" r="1.1" fill="currentColor" stroke="none"/><circle cx="4" cy="18" r="1.1" fill="currentColor" stroke="none"/>',
    heart: '<path d="M20.6 5.2a5.2 5.2 0 0 0-7.4 0L12 6.4l-1.2-1.2a5.2 5.2 0 0 0-7.4 7.4L12 21l7.6-7.6 1-1.1a5.2 5.2 0 0 0 0-7.1Z"/><path d="M4.2 12.2h4l1.8-2.8 3.2 5.6 1.8-2.8h4.8"/>',
    bell: '<path d="M18 8.5a6 6 0 0 0-12 0c0 6.5-2.8 6.8-2.8 8.5h17.6c0-1.7-2.8-2-2.8-8.5Z"/><path d="M9.8 20.5a2.4 2.4 0 0 0 4.4 0"/>',
    sprout: '<path d="M12 21v-9.5"/><path d="M12 12.5C12 7.5 8.2 5 4 5c0 4.2 2.2 8 8 7.5Z"/><path d="M12 10.5c0-3.4 3-6.5 8-6.5 0 4.2-3 7.3-8 6.5Z"/>',
    layers: '<path d="m12 3 9 4.8-9 4.8-9-4.8L12 3Z"/><path d="m3 12.2 9 4.8 9-4.8"/><path d="m3 16.6 9 4.8 9-4.8"/>',
    thermo: '<path d="M14 14.6V5a2 2 0 0 0-4 0v9.6a4.2 4.2 0 1 0 4 0Z"/><path d="M12 9v7.2"/><circle cx="12" cy="17.6" r="1.2" fill="currentColor" stroke="none"/>',
    cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.6" y="9.6" width="4.8" height="4.8" rx=".6"/><path d="M9 2.5V6M15 2.5V6M9 18v3.5M15 18v3.5M2.5 9H6M2.5 15H6M18 9h3.5M18 15h3.5"/>',
    log: '<path d="M14 3H6.5A1.5 1.5 0 0 0 5 4.5v15A1.5 1.5 0 0 0 6.5 21h11a1.5 1.5 0 0 0 1.5-1.5V8l-5-5Z"/><path d="M14 3v5h5M9 13h6M9 17h4.5M9 9h2"/>',
    calendar: '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M16 3v4M8 3v4M3.5 10h17"/><path d="M8 14h1.5M11.2 14h1.5M14.5 14H16M8 17.2h1.5M11.2 17.2h1.5"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2.5 12h2M19.5 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>',
    cloud: '<path d="M17.2 19H7.2a5 5 0 0 1-.9-9.9A6 6 0 0 1 18 9.8a4.6 4.6 0 0 1-.8 9.2Z"/>',
    menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
    close: '<path d="M6 6l12 12M18 6 6 18"/>',
    search: '<circle cx="11" cy="11" r="6.6"/><path d="m20 20-3.6-3.6"/>',
    chevronDown: '<path d="m6 9 6 6 6-6"/>',
    chevronRight: '<path d="m9 6 6 6-6 6"/>',
    chevronLeft: '<path d="m15 6-6 6 6 6"/>',
    arrowRight: '<path d="M4 12h15.5M13.5 6l6 6-6 6"/>',
    arrowUpRight: '<path d="M7 17 17 7M8.5 7H17v8.5"/>',
    arrowDown: '<path d="M12 4v15.5M6 13.5l6 6 6-6"/>',
    upload: '<path d="M12 16V4.5M7 9.5l5-5 5 5M4 16v3a1.5 1.5 0 0 0 1.5 1.5h13A1.5 1.5 0 0 0 20 19v-3"/>',
    image: '<rect x="3" y="4" width="18" height="16" rx="2.2"/><circle cx="8.4" cy="9.4" r="1.7"/><path d="m21 15.2-4.8-4.8L5 20"/>',
    video: '<rect x="3" y="6" width="12.5" height="12" rx="2.2"/><path d="m15.5 10.2 5.5-3v9.6l-5.5-3z"/>',
    play: '<path d="M7.5 4.8v14.4L19 12 7.5 4.8Z" fill="currentColor" stroke="none"/>',
    check: '<path d="m5 12.6 4.4 4.4L19 7.2"/>',
    checkCircle: '<circle cx="12" cy="12" r="9"/><path d="m8.2 12.4 2.7 2.7 5.1-5.6"/>',
    alert: '<circle cx="12" cy="12" r="9"/><path d="M12 7.4v5.8M12 16.4v.3"/>',
    alertTriangle: '<path d="M10.3 4.2 2.8 17a2 2 0 0 0 1.7 3h15a2 2 0 0 0 1.7-3L13.7 4.2a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4.2M12 16.8v.2"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.6v.3"/>',
    refresh: '<path d="M20 11.2A8 8 0 0 0 5.7 6.8L3 9.5M3 4.5v5h5M4 12.8a8 8 0 0 0 14.3 4.4L21 14.5M21 19.5v-5h-5"/>',
    logout: '<path d="M10 4H5.5A1.5 1.5 0 0 0 4 5.5v13A1.5 1.5 0 0 0 5.5 20H10"/><path d="m15 8 4 4-4 4M19 12H9"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4.2 21a7.8 7.8 0 0 1 15.6 0"/>',
    users: '<circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.9a3.5 3.5 0 0 1 0 6.2M17.5 14.2A6.3 6.3 0 0 1 21.5 20"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
    eyeOff: '<path d="m3 3 18 18"/><path d="M10.6 5.2A10.7 10.7 0 0 1 12 5c6.4 0 10 7 10 7a17.6 17.6 0 0 1-3.2 4.1M6.5 6.6A17.5 17.5 0 0 0 2 12s3.6 7 10 7a10.3 10.3 0 0 0 4.3-.9"/><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    trash: '<path d="M4 7h16M9.5 7V4h5v3M6.5 7l.8 13h9.4l.8-13M10 11v5.5M14 11v5.5"/>',
    download: '<path d="M12 4v12M7 11l5 5 5-5M4.5 20h15"/>',
    printer: '<path d="M6.5 9V3.5h11V9M6.5 18H4a1.5 1.5 0 0 1-1.5-1.5v-6A1.5 1.5 0 0 1 4 9h16a1.5 1.5 0 0 1 1.5 1.5v6A1.5 1.5 0 0 1 20 18h-2.5"/><rect x="6.5" y="14" width="11" height="6.5" rx="1"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.3l3.3 2"/>',
    scale: '<path d="M12 3.5V21M7.5 21h9M5 7h14M5 7l-3 6.5a4 4 0 0 0 6 0L5 7ZM19 7l-3 6.5a4 4 0 0 0 6 0L19 7Z"/>',
    activity: '<path d="M3 12h4l2.5-7 5 14 2.5-7h4"/>',
    wind: '<path d="M3 8h10a3 3 0 1 0-3-3M3 12h15a3 3 0 1 1-3 3M3 16h6a2.5 2.5 0 1 1-2.5 2.5"/>',
    droplet: '<path d="M12 3s6 6.5 6 11a6 6 0 0 1-12 0c0-4.5 6-11 6-11Z"/>',
    bulb: '<path d="M9 18h6M10 21h4M8.5 15.5a6 6 0 1 1 7 0c-.8.6-1.2 1.4-1.2 2.5h-4.6c0-1.1-.4-1.9-1.2-2.5Z"/>',
    wifi: '<path d="M2.5 9a15 15 0 0 1 19 0M5.5 12.5a10.5 10.5 0 0 1 13 0M8.5 16a5.5 5.5 0 0 1 7 0"/><circle cx="12" cy="19.3" r="1" fill="currentColor" stroke="none"/>',
    pin: '<path d="M12 21s7-6 7-12a7 7 0 1 0-14 0c0 6 7 12 7 12Z"/><circle cx="12" cy="9" r="2.5"/>',
    edit: '<path d="M4 20h4L19 9l-4-4L4 16v4Z"/><path d="m13.5 6.5 4 4"/>',
    grain: '<path d="M12 21V8"/><path d="M12 9c-3.2 0-4.8-2.2-4.8-5C10.4 4 12 6.2 12 9ZM12 9c3.2 0 4.8-2.2 4.8-5C13.6 4 12 6.2 12 9ZM12 14.5c-3.2 0-4.8-2.2-4.8-5 3.2 0 4.8 2.2 4.8 5ZM12 14.5c3.2 0 4.8-2.2 4.8-5-3.2 0-4.8 2.2-4.8 5Z"/>',
    book: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H19v15H6.5A2.5 2.5 0 0 0 4 20.5v-15Z"/><path d="M4 20.5A2.5 2.5 0 0 0 6.5 20H19M8 7.5h7"/>',
    filter: '<path d="M4 5h16l-6 7.6V19l-4 1.5v-7.9L4 5Z"/>',
    flag: '<path d="M5.5 21V4M5.5 4.5h11l-2 4 2 4h-11"/>',
    undo: '<path d="M9 7 4 12l5 5"/><path d="M4 12h10a6 6 0 0 1 6 6"/>',
    shield: '<path d="M12 3 4.5 6v6c0 4.5 3.2 7.7 7.5 9 4.3-1.3 7.5-4.5 7.5-9V6L12 3Z"/><path d="m9 12 2 2 4-4"/>',
    zap: '<path d="M13 2 4 14h7l-1 8 9-12h-7l1-8Z"/>',
    compass: '<circle cx="12" cy="12" r="9"/><path d="m16 8-2.5 5.5L8 16l2.5-5.5L16 8Z"/>',
    inbox: '<path d="M5.5 5h13L21 13v6H3v-6L5.5 5Z"/><path d="M3 13h5l1.5 3h5L16 13h5"/>',
    leaf: '<path d="M20 4C10 4 4 9 4 16c0 2 1.3 4 1.3 4S11 20 16 15c3-3 4-7 4-11Z"/><path d="M4 20C8 14 12 10 17 7"/>',
    chart: '<path d="M4 20V4M4 20h16"/><path d="M8 16v-5M12 16V7M16 16v-8"/>',
    target: '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><circle cx="12" cy="12" r="1" fill="currentColor" stroke="none"/>',
    feather: '<path d="M20 4c-7 0-12 4.5-12 11v5M8 15c3-4 6.5-6.5 10-8M11 12h5"/>',
    lock: '<rect x="5" y="10.5" width="14" height="10" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5M12 14.5v2.5"/>'
  };

  function icon(name, size) {
    size = size || 18;
    const body = ICONS[name] || ICONS.info;
    return '<span class="ico" style="font-size:' + size + 'px" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" focusable="false">' + body + '</svg></span>';
  }

  function hydrateIcons(root) {
    (root || document).querySelectorAll('[data-icon]').forEach(function (el) {
      el.innerHTML = icon(el.dataset.icon, el.dataset.size || 18);
    });
  }

  /* ------------------------------------------------------------------------
     品牌徽记：松针绿印章里的公鸡头
     ------------------------------------------------------------------------ */
  function brandMark(size) {
    const s = size || 44;
    return '' +
      '<svg viewBox="0 0 48 48" width="' + s + '" height="' + s + '" role="img" aria-label="青禾牧场徽记">' +
      '<rect x="1" y="1" width="46" height="46" rx="12" fill="#1B3E30"/>' +
      '<rect x="3.6" y="3.6" width="40.8" height="40.8" rx="9.6" fill="none" stroke="#F2E6C9" stroke-opacity=".3" stroke-width="1"/>' +
      '<circle cx="23.5" cy="27" r="14.2" fill="#F0DCAD"/>' +
      '<path d="M17 21c-2.2-6.4 3.6-9.6 6-4.2 1.2-6 7.2-6 6.8-.2 5.2-4.6 10.6.6 5.6 6.4-4.8 1.6-13.6 1.4-18.4-2Z" fill="#C75B38"/>' +
      '<path d="M15 33c1.8-7.2 6.4-11 12.4-10 5.2.8 8.2 5 7.6 10.2-3.4 4-15.8 4.2-20-.2Z" fill="#E2AE58"/>' +
      '<ellipse cx="30" cy="27" rx="7" ry="6.4" fill="#F0DCAD"/>' +
      '<path d="M35 25.2 43.8 28l-8.6 3.4Z" fill="#D49A3A"/>' +
      '<path d="M35.8 31.2c4.6.4 5 6.2.2 7.6-3.4 1-5-2.2-4.2-4.8Z" fill="#C75B38"/>' +
      '<circle cx="30.8" cy="25.6" r="2.1" fill="#1E2D24"/>' +
      '<circle cx="31.5" cy="25" r=".65" fill="#FFF6E0"/>' +
      '<path d="M14 18c2.8 2.2 2 6.8-.8 8.4-2-2-2-5.8.8-8.4Z" fill="#3E7457" opacity=".85"/>' +
      '</svg>';
  }

  /* ------------------------------------------------------------------------
     鸡的原创矢量造型
     局部坐标：双脚落点 (0,0)，默认朝右；外层由 JS / transform 控制位移与朝向
     ------------------------------------------------------------------------ */
  function chickenDefs(p) {
    return '' +
      '<linearGradient id="' + p + '-rbody" x1="0" y1="0" x2=".9" y2="1"><stop offset="0" stop-color="#D7713A"/><stop offset=".55" stop-color="#9D4020"/><stop offset="1" stop-color="#622514"/></linearGradient>' +
      '<linearGradient id="' + p + '-rcape" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#F8CD6E"/><stop offset=".55" stop-color="#EBA345"/><stop offset="1" stop-color="#D27A2C"/></linearGradient>' +
      '<linearGradient id="' + p + '-hbody" x1="0" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#FFF7E6"/><stop offset=".55" stop-color="#F3DFBB"/><stop offset="1" stop-color="#E2C18B"/></linearGradient>' +
      '<linearGradient id="' + p + '-chick" x1="0" y1="0" x2=".7" y2="1"><stop offset="0" stop-color="#FFF0A4"/><stop offset=".6" stop-color="#FBD45F"/><stop offset="1" stop-color="#F0B13A"/></linearGradient>' +
      '<linearGradient id="' + p + '-tail" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#3E7868"/><stop offset="1" stop-color="#143A32"/></linearGradient>';
  }

  function roosterArt(p) {
    return '' +
      '<g class="chicken-art rooster-art">' +
        '<ellipse cx="2" cy="5" rx="60" ry="9" fill="#1E3426" opacity=".18"/>' +
        '<g stroke="#D39332" stroke-width="6.4" stroke-linecap="round" fill="none">' +
          '<path d="M-8 -58-10 -6"/><path d="M-10 -6-26 1M-10 -6-13 2M-10 -6 7 -1" stroke-width="4.2"/>' +
          '<path d="M18 -56 24 -6"/><path d="M24 -6 9 1M24 -6 25 2M24 -6 42 -1" stroke-width="4.2"/>' +
          '<path d="M-10 -6-10 -36M24 -6 21 -34" stroke="#E7AB48" stroke-width="2" opacity=".55"/>' +
        '</g>' +
        '<g class="chicken-body">' +
          '<path d="M-34 -112C-92 -132-112 -184-84 -216-62 -192-42 -162-22 -128Z" fill="url(#' + p + '-tail)"/>' +
          '<path d="M-30 -104C-96 -108-124 -150-116 -192-86 -168-58 -140-22 -116Z" fill="#214D41"/>' +
          '<path d="M-26 -96C-84 -82-114 -106-120 -146-90 -134-58 -116-18 -106Z" fill="#2C5B4C"/>' +
          '<path d="M-24 -102C-58 -114-80 -138-78 -164-54 -142-36 -124-14 -112Z" fill="#8F3E1E"/>' +
          '<path d="M-40 -116C-72 -138-88 -168-82 -194" fill="none" stroke="#8FB8A3" stroke-width="2.2" opacity=".5" stroke-linecap="round"/>' +
          '<path d="M-38 -108C-78 -112-100 -140-102 -170" fill="none" stroke="#7FAA95" stroke-width="1.8" opacity=".4" stroke-linecap="round"/>' +
          '<path d="M-48 -92C-44 -124-12 -142 20 -132 48 -123 60 -96 52 -68 44 -42 18 -34-8 -38-34 -42-54 -64-48 -92Z" fill="url(#' + p + '-rbody)"/>' +
          '<path d="M43 -68C48 -60 42 -48 30 -41" fill="none" stroke="#E9A05D" stroke-width="2.2" opacity=".5" stroke-linecap="round"/>' +
          '<g class="wing-tip">' +
            '<path d="M-18 -102C4 -118 34 -110 42 -86 42 -68 26 -56 6 -58-10 -60-24 -76-18 -102Z" fill="#7E3117"/>' +
            '<path d="M-10 -98C8 -108 28 -102 35 -86" fill="none" stroke="#E4A05C" stroke-width="2.2" opacity=".58" stroke-linecap="round"/>' +
            '<path d="M-12 -86C4 -94 20 -90 28 -78" fill="none" stroke="#E4A05C" stroke-width="1.9" opacity=".44" stroke-linecap="round"/>' +
            '<path d="M-10 -74C2 -80 14 -78 21 -70" fill="none" stroke="#E4A05C" stroke-width="1.7" opacity=".36" stroke-linecap="round"/>' +
          '</g>' +
        '</g>' +
        '<g class="rooster-neck">' +
          '<path d="M50 -166C42 -144 40 -124 28 -104 14 -104-2 -114-8 -134 0 -140 6 -154 10 -166 14 -182 24 -192 36 -191 46 -190 53 -181 50 -166Z" fill="url(#' + p + '-rcape)"/>' +
          '<path d="M12 -164q9 7 18 1M8 -148q11 8 22 1M6 -131q13 9 27 2M24 -180q9 5 17 1" fill="none" stroke="#A8561F" stroke-width="2.2" opacity=".48" stroke-linecap="round"/>' +
          '<path d="M-2 -134C6 -126 14 -118 26 -112" fill="none" stroke="#F8D589" stroke-width="2" opacity=".62" stroke-linecap="round"/>' +
          '<path d="M17 -186c-5-14 4-21 10-11 2-14 14-14 15-1 9-9 19 2 10 12-5 6-27 6-35 0Z" fill="#C9442A"/>' +
          '<path d="M24 -193c3-7 10-8 12-1" fill="none" stroke="#EE8B63" stroke-width="2" opacity=".65" stroke-linecap="round"/>' +
          '<circle cx="35" cy="-171" r="21" fill="url(#' + p + '-rcape)"/>' +
          '<ellipse cx="43" cy="-173" rx="8.5" ry="7.5" fill="#E06C3B" opacity=".8"/>' +
          '<path d="M49 -157c9 1 12 14 5 21-7 4-12-6-10-15Z" fill="#C9442A"/>' +
          '<path d="M50 -152c4 4 4 10 1 13" fill="none" stroke="#E9825C" stroke-width="1.8" opacity=".55" stroke-linecap="round"/>' +
          '<path d="M54 -175 78 -165 54 -158Z" fill="#E5A33A"/>' +
          '<path d="M54 -158 70 -160 54 -151Z" fill="#B67622"/>' +
          '<path d="M56 -172 72 -166" fill="none" stroke="#F6C974" stroke-width="1.5" opacity=".6" stroke-linecap="round"/>' +
          '<circle cx="43" cy="-175" r="4.7" fill="#241712"/>' +
          '<circle cx="44.6" cy="-176.6" r="1.5" fill="#FFF5DD"/>' +
          '<circle cx="31" cy="-172" r="2.2" fill="#FFF0D2" opacity=".7"/>' +
        '</g>' +
      '</g>';
  }

  function henArt(p) {
    return '' +
      '<g class="chicken-art hen-art">' +
        '<ellipse cx="0" cy="4" rx="48" ry="8" fill="#1E3426" opacity=".16"/>' +
        '<g stroke="#D09A3C" stroke-width="5" stroke-linecap="round" fill="none">' +
          '<path d="M-8 -40-10 -4"/><path d="M-10 -4-23 2M-10 -4-11 2M-10 -4 3 1" stroke-width="3.4"/>' +
          '<path d="M12 -40 15 -4"/><path d="M15 -4 3 2M15 -4 16 2M15 -4 29 1" stroke-width="3.4"/>' +
          '<path d="M-10 -4-9 -24M15 -4 14 -24" stroke="#E9B458" stroke-width="1.7" opacity=".6"/>' +
        '</g>' +
        '<g class="chicken-body">' +
          '<path d="M-28 -82C-54 -90-68 -114-62 -136-48 -124-32 -110-16 -98Z" fill="#EFD9B2"/>' +
          '<path d="M-26 -78C-60 -78-78 -94-76 -114-56 -106-38 -98-16 -90Z" fill="#DDBC8C"/>' +
          '<path d="M-22 -74C-50 -64-70 -70-78 -86-58 -82-38 -76-16 -78Z" fill="#C9A470"/>' +
          '<path d="M-28 -84C-46 -94-56 -110-58 -124" fill="none" stroke="#F9EBCF" stroke-width="1.8" opacity=".72" stroke-linecap="round"/>' +
          '<path d="M-40 -62C-34 -90-6 -106 22 -100 42 -95 52 -78 48 -58 44 -38 24 -26 0 -26-24 -26-48 -40-42 -62Z" fill="url(#' + p + '-hbody)"/>' +
          '<g fill="#B58D5A" opacity=".4">' +
            '<ellipse cx="-16" cy="-64" rx="4" ry="3.2"/><ellipse cx="-2" cy="-54" rx="3" ry="2.3"/><ellipse cx="14" cy="-76" rx="3.4" ry="2.6"/>' +
            '<ellipse cx="-26" cy="-50" rx="2.8" ry="2.1"/><ellipse cx="27" cy="-45" rx="3.3" ry="2.4"/><ellipse cx="-4" cy="-84" rx="2.6" ry="2"/>' +
            '<ellipse cx="9" cy="-38" rx="2.8" ry="2"/><ellipse cx="-30" cy="-70" rx="2.2" ry="1.8"/><ellipse cx="-20" cy="-42" rx="2.4" ry="1.9"/>' +
          '</g>' +
          '<g class="wing-tip">' +
            '<path d="M-10 -80C8 -94 32 -86 37 -66 37 -52 22 -44 6 -48-8 -52-17 -64-10 -80Z" fill="#F7E8CD" stroke="#CBA979" stroke-width="1.5"/>' +
            '<path d="M0 -72q12 1 23 8M-3 -62q13 2 24 7M-1 -53q10 1 19 5" fill="none" stroke="#C09B68" stroke-width="1.8" opacity=".65" stroke-linecap="round"/>' +
          '</g>' +
        '</g>' +
        '<g class="hen-head">' +
          '<path d="M26 -92C28 -110 36 -123 46 -126 57 -128 64 -120 62 -110 60 -102 54 -97 49 -88 42 -80 28 -82 26 -92Z" fill="url(#' + p + '-hbody)"/>' +
          '<path d="M41 -126c-3-10 4-14 8-6 2-9 10-9 11 0 7-5 12 2 7 9-6 2-21 2-26-3Z" fill="#C94B2F"/>' +
          '<circle cx="49" cy="-110" r="13.5" fill="#FFF3DD"/>' +
          '<ellipse cx="47" cy="-116" rx="5" ry="5.5" fill="#DF6A42" opacity=".38"/>' +
          '<circle cx="54" cy="-112" r="3" fill="#261812"/><circle cx="55" cy="-113.2" r="1" fill="#FFF5DD"/>' +
          '<path d="M58 -99c6 1 8 10 2 13-5 2-8-4-6-10Z" fill="#C94B2F"/>' +
          '<path d="M62 -112 75 -107 62 -103Z" fill="#DFA13B"/><path d="M62 -103 70 -105 62 -100Z" fill="#B77A25"/>' +
        '</g>' +
      '</g>';
  }

  function chickArt(p) {
    return '' +
      '<g class="chicken-art chick-art">' +
        '<ellipse cx="0" cy="2.6" rx="27" ry="5.5" fill="#1E3426" opacity=".16"/>' +
        '<g stroke="#D99A35" stroke-width="2.6" stroke-linecap="round" fill="none">' +
          '<path d="M-6 -11-7 0"/><path d="M-7 0-13 2M-7 0 0 2" stroke-width="1.9"/>' +
          '<path d="M6 -11 7 0"/><path d="M7 0 1 2M7 0 14 2" stroke-width="1.9"/>' +
        '</g>' +
        '<path d="M-26 -26C-26 -42-12 -52 2 -50 10 -50 18 -46 24 -40 26 -28 18 -12 2 -12-12 -12-26 -16-26 -26Z" fill="url(#' + p + '-chick)"/>' +
        '<path d="M-12 -30C-2 -37 8 -31 6 -21 0 -14-12 -18-12 -30Z" fill="#F7C455" stroke="#DDA137" stroke-width="1.4"/>' +
        '<circle cx="16" cy="-40" r="15.5" fill="#FFE88F"/>' +
        '<path d="M9 -52c0-7 5-8 6-3 1-7 7-7 7-1 4-4 8 0 5 5-5 2-13 2-18-1Z" fill="#FFE88F"/>' +
        '<ellipse cx="16" cy="-36" rx="4" ry="3.6" fill="#F09A6B" opacity=".45"/>' +
        '<circle cx="22" cy="-42" r="2.5" fill="#2A1B14"/><circle cx="22.8" cy="-43" r=".85" fill="#FFF6E0"/>' +
        '<path d="M29.5 -41 38 -37.5 29.5 -34Z" fill="#E38C2E"/>' +
      '</g>';
  }

  function chickenWrap(id, art, x, y, scale, dir, range, extraClass) {
    return '<g class="chicken ' + (extraClass || '') + '" data-id="' + id + '" data-x="' + x + '" data-y="' + y + '" data-scale="' + scale + '" data-dir="' + dir + '" data-home-x="' + x + '" data-home-y="' + y + '" data-range="' + range + '" transform="translate(' + x + ' ' + y + ') scale(' + (scale * dir) + ' ' + scale + ')">' + art + '</g>';
  }

  /* ------------------------------------------------------------------------
     登录页场景：牧场清晨
     ------------------------------------------------------------------------ */
  function loginScene() {
    const p = 'ls';
    const daisy = function (cx, cy, color) {
      const petals = [0, 60, 120, 180, 240, 300].map(function (a) {
        return '<ellipse cx="0" cy="-8" rx="4.2" ry="7.4" fill="#FFF9EC" transform="rotate(' + a + ')"/>';
      }).join('');
      return '<g transform="translate(' + cx + ' ' + cy + ')"><path d="M0 4C-2 18 2 30 0 44" stroke="#4F7D46" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M0 28c-8-2-12-8-13-14 8 0 12 5 13 14Z" fill="#5E8C50"/>' + petals + '<circle r="5" fill="' + (color || '#E1A43B') + '"/><circle r="2.2" fill="#B87A26"/></g>';
    };

    function tuft(x, y, s, color, cls) {
      return '<g transform="translate(' + x + ' ' + y + ') scale(' + s + ')"><g class="' + cls + '"><path d="M0 0C-4-18-10-25-19-31-8-27-2-16 0-6 0-23 2-35 7-46 8-29 6-14 4-4 8-17 17-25 26-29 19-18 12-8 10 0Z" fill="' + color + '"/></g></g>';
    }

    function cloud(x, y, s, cls, op) {
      return '<g transform="translate(' + x + ' ' + y + ') scale(' + s + ')" opacity="' + (op || .82) + '"><g class="' + cls + '" fill="#FFF9EB"><ellipse cx="0" cy="16" rx="72" ry="20"/><circle cx="-34" cy="2" r="25"/><circle cx="4" cy="-12" r="35"/><circle cx="46" cy="3" r="24"/><ellipse cx="10" cy="20" rx="88" ry="14" opacity=".65"/></g></g>';
    }

    // 篱笆：留出通往谷仓的小门
    let fence = '';
    [[470, 695], [882, 1420]].forEach(function (seg) {
      const a = seg[0], b = seg[1];
      fence += '<g stroke-linecap="round">' +
        '<path d="M' + a + ' 584H' + b + 'M' + a + ' 606H' + b + '" stroke="#EAD6AD" stroke-width="10"/>' +
        '<path d="M' + a + ' 581H' + b + 'M' + a + ' 603H' + b + '" stroke="#FBF0D8" stroke-width="3" opacity=".8"/>' +
        '<path d="M' + a + ' 589H' + b + 'M' + a + ' 611H' + b + '" stroke="#BFa47A" stroke-width="2" opacity=".55"/>';
      for (let x = a; x <= b; x += 74) {
        fence += '<rect x="' + (x - 5) + '" y="552" width="10" height="66" rx="3" fill="#E2C99A"/><rect x="' + (x - 5) + '" y="552" width="3.5" height="66" rx="1.5" fill="#F8E8C9"/><path d="M' + x + ' 552l5-8 5 8Z" fill="#D9BD8B"/>';
      }
      fence += '</g>';
    });

    // 草丛与野花
    let flora = '';
    const tufts = [
      [40, 880, 1.7, '#4E7948', 'sway-a'], [168, 870, 1.3, '#5E8A50', 'sway-b'], [262, 886, 1.2, '#3F6B44', 'sway-c'],
      [520, 882, 1.3, '#58844D', 'sway-b'], [612, 890, 1.55, '#467144', 'sway-a'], [706, 884, 1.1, '#638F54', 'sway-c'],
      [844, 886, 1.4, '#487347', 'sway-b'], [952, 878, 1.25, '#5B874F', 'sway-a'],
      [154, 812, 1.05, '#5E8A50', 'sway-c'], [430, 836, 1.0, '#5A864F', 'sway-a'], [566, 836, .95, '#4C7848', 'sway-b'],
      [866, 832, 1.0, '#567F4C', 'sway-c'], [980, 846, 1.15, '#477345', 'sway-a'],
      [84, 700, .9, '#70985A', 'sway-b'], [468, 668, .8, '#6D9659', 'sway-c'], [936, 674, .85, '#6C9458', 'sway-a'],
      [1320, 780, 1.2, '#4E7948', 'sway-a'], [1180, 862, 1.45, '#447044', 'sway-b'], [1376, 866, 1.35, '#5B874F', 'sway-c']
    ];
    tufts.forEach(function (t) { flora += tuft(t[0], t[1], t[2], t[3], t[4]); });
    const flowers = [[92, 848, 1.0], [214, 858, .8], [318, 866, .72], [476, 858, .85], [562, 866, .7], [644, 874, .82], [772, 870, .75], [874, 864, .85], [990, 842, .78], [392, 806, .62], [596, 812, .6], [922, 790, .55], [118, 760, .62], [310, 836, .55], [520, 824, .5], [870, 752, .5]];
    const flowerHTML = flowers.map(function (f, i) {
      return '<g transform="translate(' + f[0] + ' ' + f[1] + ') scale(' + f[2] + ')">' + daisy(0, -44, i % 3 === 0 ? '#E7B04A' : '#E1A43B') + '</g>';
    }).join('');

    const trees = '' +
      // 左侧大树
      '<g>' +
        '<path d="M18 700C42 640 54 560 48 470 46 430 72 410 84 450 92 530 84 620 108 700Z" fill="#7A5137"/>' +
        '<path d="M46 540C24 500 4 470-8 430 18 456 40 478 58 512Z" fill="#7A5137"/>' +
        '<path d="M70 500C92 460 112 438 136 420 120 456 102 486 84 522Z" fill="#7A5137"/>' +
        '<circle cx="-4" cy="388" r="104" fill="url(#ls-leafA)"/>' +
        '<circle cx="82" cy="350" r="92" fill="url(#ls-leafB)"/>' +
        '<circle cx="122" cy="430" r="64" fill="url(#ls-leafA)"/>' +
        '<circle cx="18" cy="302" r="62" fill="url(#ls-leafB)" opacity=".92"/>' +
        '<circle cx="-18" cy="448" r="56" fill="#3F7748" opacity=".78"/>' +
        '<path d="M18 330q30 20 58 8M52 292q24 18 52 8M70 404q28 16 56 4" fill="none" stroke="#C5DD94" stroke-width="3" opacity=".35" stroke-linecap="round"/>' +
        '<g fill="#D2623A"><circle cx="38" cy="368" r="7"/><circle cx="98" cy="322" r="6"/><circle cx="116" cy="410" r="6.5"/><circle cx="-10" cy="420" r="5.5"/><circle cx="58" cy="432" r="5.5"/></g>' +
        '<g fill="#F2B45A"><circle cx="34" cy="364" r="2" opacity=".6"/><circle cx="96" cy="319" r="1.8" opacity=".6"/></g>' +
      '</g>' +
      // 远处果园树列
      '<g opacity=".95">' +
        [['#93B777', 560, 505, 46], ['#86AE70', 640, 492, 38], ['#9CBE7F', 930, 498, 48], ['#88B074', 1010, 486, 40], ['#96B97A', 1290, 505, 52], ['#7FA46C', 1398, 490, 44]].map(function (t) {
          return '<circle cx="' + t[1] + '" cy="' + t[2] + '" r="' + t[3] + '" fill="' + t[0] + '"/><rect x="' + (t[1] - 4) + '" y="' + (t[2] + t[3] - 8) + '" width="8" height="' + (46 - t[3] * .3) + '" fill="#80603F"/>';
        }).join('') +
      '</g>' +
      // 右侧苹果树（卡片左边露出半棵）
      '<g>' +
        '<path d="M902 700C900 632 906 566 900 502 899 474 922 470 928 498 934 566 926 632 944 700Z" fill="#7A5137"/>' +
        '<circle cx="880" cy="436" r="88" fill="url(#ls-leafA)"/>' +
        '<circle cx="942" cy="392" r="78" fill="url(#ls-leafB)"/>' +
        '<circle cx="972" cy="480" r="66" fill="url(#ls-leafA)"/>' +
        '<circle cx="852" cy="512" r="48" fill="#427A4B" opacity=".72"/>' +
        '<path d="M852 410q28 20 58 8M910 366q28 16 54 6" fill="none" stroke="#C5DD94" stroke-width="3" opacity=".35" stroke-linecap="round"/>' +
        '<g fill="#D2623A"><circle cx="858" cy="454" r="6.5"/><circle cx="914" cy="410" r="6"/><circle cx="956" cy="470" r="6"/><circle cx="898" cy="516" r="5.5"/><circle cx="932" cy="382" r="5"/></g>' +
      '</g>' +
      // 右侧边缘高树（卡片主视觉之外）
      '<g opacity=".96">' +
        '<path d="M1268 720C1262 650 1268 590 1262 530 1260 504 1282 500 1288 528 1296 590 1288 650 1304 720Z" fill="#785137"/>' +
        '<circle cx="1238" cy="470" r="92" fill="#5A8B5C"/><circle cx="1318" cy="438" r="84" fill="#6B9C66"/><circle cx="1350" cy="522" r="74" fill="#4D7F56"/>' +
        '<circle cx="1216" cy="542" r="52" fill="#42734D" opacity=".7"/>' +
        '<g fill="#D8913B"><circle cx="1250" cy="492" r="6"/><circle cx="1310" cy="462" r="5.5"/><circle cx="1338" cy="548" r="5.5"/><circle cx="1222" cy="432" r="5"/></g>' +
      '</g>';

    const birds = '<g fill="none" stroke="#5F7468" stroke-width="2.2" stroke-linecap="round" opacity=".72"><path d="M454 128q9-9 18 0q9-9 18 0"/><path d="M508 106q7-7 14 0q7-7 14 0"/><path d="M558 138q6-6 12 0q6-6 12 0"/></g>';

    return '' +
      '<svg class="scene-svg" viewBox="0 0 1440 900" preserveAspectRatio="xMidYMax slice" role="img" aria-label="清晨的青禾牧场：木屋、篱笆、苹果树和一群正在散步的散养鸡。点击草地可以撒谷子。">' +
      '<defs>' +
        chickenDefs(p) +
        '<linearGradient id="ls-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7E3BD"/><stop offset=".34" stop-color="#F3E8CF"/><stop offset=".62" stop-color="#D8E6DF"/><stop offset="1" stop-color="#C5DACD"/></linearGradient>' +
        '<radialGradient id="ls-sun" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FFE6A0" stop-opacity=".95"/><stop offset=".55" stop-color="#FFE6A0" stop-opacity=".38"/><stop offset="1" stop-color="#FFE6A0" stop-opacity="0"/></radialGradient>' +
        '<linearGradient id="ls-ground" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#DDE2AE"/><stop offset=".22" stop-color="#C0D18B"/><stop offset=".62" stop-color="#93B56B"/><stop offset="1" stop-color="#749853"/></linearGradient>' +
        '<linearGradient id="ls-path" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F0DDB2"/><stop offset="1" stop-color="#E4CB98"/></linearGradient>' +
        '<linearGradient id="ls-leafA" x1="0" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#9CBF6C"/><stop offset="1" stop-color="#3F7849"/></linearGradient>' +
        '<linearGradient id="ls-leafB" x1="0" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#B6D27E"/><stop offset="1" stop-color="#5A9157"/></linearGradient>' +
        '<linearGradient id="ls-wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7E7C6"/><stop offset="1" stop-color="#E6CDA0"/></linearGradient>' +
        '<linearGradient id="ls-roof" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#DB7B4F"/><stop offset="1" stop-color="#B45030"/></linearGradient>' +
        '<pattern id="ls-roof-lines" width="16" height="16" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)"><path d="M0 0V16" stroke="#F0A276" stroke-width="1.6" opacity=".35"/></pattern>' +
      '</defs>' +

      // 天空
      '<rect width="1440" height="900" fill="url(#ls-sky)"/>' +

      // 太阳与光晕
      '<g class="sun-halo"><circle cx="196" cy="182" r="176" fill="url(#ls-sun)"/><circle cx="196" cy="182" r="66" fill="#F8D98D"/><circle cx="196" cy="182" r="54" fill="#FBE5AC" opacity=".85"/></g>' +

      // 云与飞鸟
      cloud(1006, 128, 1.05, 'cloud-a', .86) +
      cloud(596, 142, .72, 'cloud-b', .74) +
      cloud(1360, 214, .68, 'cloud-a', .62) +
      birds +

      // 远山
      '<path d="M0 520C150 434 282 462 420 504 556 546 642 462 800 454 958 446 1046 520 1184 490 1296 466 1378 480 1440 456V900H0Z" fill="#B4C9B1"/>' +
      '<path d="M0 574C140 522 258 550 382 576 522 606 652 530 802 548 982 568 1100 600 1242 560 1332 534 1400 548 1440 540V900H0Z" fill="#9BB899"/>' +
      '<path d="M720 500C800 474 880 462 956 486 920 508 848 520 790 512Z" fill="#C6D8BE" opacity=".55"/>' +

      // 风车
      '<g transform="translate(242 466)">' +
        '<ellipse cx="3" cy="134" rx="34" ry="8" fill="#5E7E58" opacity=".3"/>' +
        '<path d="M-14 134-6 0H9L21 134Z" fill="#EFE1C5" stroke="#B39E79" stroke-width="2"/>' +
        '<path d="M-9 70 13 70M-12 104 17 104" stroke="#C8B58F" stroke-width="2" opacity=".7"/>' +
        '<path d="M-20 0 1 -28 23 0Z" fill="#B65B3C"/>' +
        '<rect x="-5" y="56" width="10" height="18" rx="5" fill="#8E6A45"/>' +
        '<g transform="translate(1 -10)"><g class="windmill-blades">' +
          '<g stroke="#7D6145" stroke-width="3"><path d="M0 0V-96M0 0H96M0 0V96M0 0H-96"/></g>' +
          '<g fill="#F8ECD4" stroke="#B8A27D" stroke-width="2"><path d="M5-12H16V-88H5Z"/><path d="M12 5V16H88V5Z"/><path d="M-5 12H-16V88H-5Z"/><path d="M-12-5V-16H-88V-5Z"/></g>' +
          '<circle r="7" fill="#8E6A45"/><circle r="2.6" fill="#E9D7B5"/>' +
        '</g></g>' +
      '</g>' +

      // 远处树列
      '<g opacity=".95">' +
        [['#93B777', 548, 516, 43, 58], ['#86AE70', 626, 504, 36, 54], ['#9CBE7F', 934, 506, 46, 56], ['#88B074', 1012, 492, 38, 60], ['#96B97A', 1288, 512, 50, 62], ['#7FA46C', 1392, 496, 42, 62]].map(function (t) {
          return '<circle cx="' + t[1] + '" cy="' + t[2] + '" r="' + t[3] + '" fill="' + t[0] + '"/><rect x="' + (t[1] - 4) + '" y="' + (t[2] + t[3] - 8) + '" width="8" height="' + t[4] + '" fill="#80603F"/>';
        }).join('') +
      '</g>' +

      trees +

      // 草地
      '<path d="M0 608C160 588 330 604 500 590 700 572 860 596 1040 584 1210 574 1340 598 1440 578V900H0Z" fill="url(#ls-ground)"/>' +
      '<path d="M0 656C220 630 420 660 640 640 880 618 1120 650 1440 626V900H0Z" fill="#A3BF76" opacity=".38"/>' +
      // 草地上的光影
      '<ellipse cx="720" cy="760" rx="420" ry="86" fill="#E7E4A9" opacity=".28"/>' +
      '<ellipse cx="280" cy="700" rx="240" ry="46" fill="#678D51" opacity=".22"/>' +

      // 通往谷仓的小路
      '<path d="M760 590C736 640 660 678 572 746 500 800 438 856 372 900H552C596 856 676 796 752 738 806 696 842 648 844 590Z" fill="url(#ls-path)" opacity=".92"/>' +
      '<g fill="#C6A977" opacity=".55"><ellipse cx="650" cy="696" rx="10" ry="3.4"/><ellipse cx="592" cy="770" rx="8" ry="3"/><ellipse cx="480" cy="842" rx="11" ry="3.6"/><ellipse cx="700" cy="668" rx="6" ry="2.2"/></g>' +

      // 谷仓
      '<g>' +
        '<ellipse cx="800" cy="589" rx="136" ry="13" fill="#41603F" opacity=".3"/>' +
        '<path d="M706 586V462L798 398 890 462V586Z" fill="url(#ls-wall)" stroke="#B08E62" stroke-width="2"/>' +
        '<path d="M866 586V470L890 462V586Z" fill="#D3B788" opacity=".6"/>' +
        '<path d="M726 480h140" stroke="#D9BF93" stroke-width="2" opacity=".6"/>' +
        '<path d="M682 470 790 390 800 401 700 478Z" fill="url(#ls-roof)"/>' +
        '<path d="M682 470 790 390 800 401 700 478Z" fill="url(#ls-roof-lines)"/>' +
        '<path d="M800 401 798 390 910 470 892 478Z" fill="#A8482C"/>' +
        '<path d="M800 401 798 390 910 470 892 478Z" fill="url(#ls-roof-lines)" opacity=".7"/>' +
        '<path d="M682 470 700 478 712 473 694 465Z" fill="#8D3A23"/>' +
        '<rect x="780" y="360" width="36" height="34" fill="#F4E2BE" stroke="#B08E62" stroke-width="2"/>' +
        '<path d="M772 360 798 338 824 360Z" fill="#B55232"/>' +
        '<rect x="790" y="369" width="16" height="18" fill="#6B422B"/>' +
        '<path d="M798 338V315" stroke="#6B422B" stroke-width="2.4"/><path d="M798 315l17 5-17 5z" fill="#D49A3A"/>' +
        '<path d="M775 483V458L798 442 821 458V483Z" fill="#73482E" stroke="#F0D9AE" stroke-width="3"/>' +
        '<path d="M775 483 821 442M821 483 775 442" stroke="#F0D9AE" stroke-width="2.4" opacity=".85"/>' +
        '<rect x="752" y="508" width="92" height="78" fill="#6C4129" stroke="#F1DDBA" stroke-width="4"/>' +
        '<path d="M798 508V586M752 547H844M760 516 790 547M836 516 806 547" stroke="#F1DDBA" stroke-width="2.5" opacity=".85" fill="none"/>' +
        '<circle cx="798" cy="548" r="3.5" fill="#D9A441"/>' +
        '<g fill="#58757B" stroke="#F1DDBA" stroke-width="3"><rect x="720" y="520" width="19" height="23"/><rect x="857" y="520" width="19" height="23"/></g>' +
        '<path d="M729.5 520v23M720 531.5h19M866.5 520v23M857 531.5h19" stroke="#F1DDBA" stroke-width="1.8"/>' +
        '<rect x="898" y="564" width="40" height="23" rx="4" fill="#E3BD63" stroke="#B68C3C" stroke-width="2"/><path d="M910 564v23M926 564v23" stroke="#B68C3C" stroke-width="1.6"/>' +
        '<path d="M894 580c8-7 18-7 26 0" fill="none" stroke="#C99F45" stroke-width="2" opacity=".7"/>' +
      '</g>' +

      // 篱笆
      fence +

      // 蝴蝶与落叶
      '<g transform="translate(548 598)"><g class="butterfly-a"><path d="M0 0C-14-16-26-6-12 4-22 12-6 16 0 6 6 16 22 12 12 4 26-6 14-16 0 0Z" fill="#E8B04C" opacity=".92"/><path d="M0-2V7" stroke="#5C4630" stroke-width="1.6"/></g></g>' +
      '<g transform="translate(910 560)"><g class="butterfly-b"><path d="M0 0C-10-12-19-4-9 3-16 9-4 12 0 4 4 12 16 9 9 3 19-4 10-12 0 0Z" fill="#F4E2BB" opacity=".92"/><path d="M0-1V5" stroke="#6B5844" stroke-width="1.3"/></g></g>' +

      // 前景草叶与野花
      flora +
      flowerHTML +
      '<g transform="translate(1168 250)"><g class="leaf-fall"><path d="M0 0C10-8 22-4 24 6 14 12 2 8 0 0Z" fill="#D49A3A"/></g></g>' +
      '<g transform="translate(640 232)"><g class="leaf-fall d2"><path d="M0 0C9-7 20-3 22 6 13 11 2 7 0 0Z" fill="#C75B38"/></g></g>' +
      '<g transform="translate(1010 180)"><g class="leaf-fall d3"><path d="M0 0C8-6 18-3 20 5 12 10 2 6 0 0Z" fill="#D9A441"/></g></g>' +

      // 撒谷子图层
      '<g class="grain-layer"></g>' +

      // 鸡群
      chickenWrap('rooster', roosterArt(p), 330, 748, 1.92, 1, 44) +
      chickenWrap('hen1', henArt(p), 612, 766, 1.46, -1, 58, 'is-idle') +
      chickenWrap('hen2', henArt(p), 852, 708, 1.06, -1, 36, 'is-idle') +
      chickenWrap('chick1', chickArt(p), 742, 804, 1.46, -1, 46) +
      chickenWrap('chick2', chickArt(p), 812, 822, 1.2, -1, 52) +
      chickenWrap('chick3', chickArt(p), 684, 828, 1.02, 1, 48) +

      // 对话气泡
      '<g class="scene-cluck" data-cluck-for="rooster"><rect x="-78" y="-42" width="156" height="40" rx="18"/><path d="M-8 0 2 12 12 0Z"/><text x="0" y="-13" text-anchor="middle">喔喔喔——</text></g>' +
      '<g class="scene-cluck" data-cluck-for="hen1"><rect x="-46" y="-34" width="92" height="32" rx="15"/><path d="M-7 0-1 9 6 0Z"/><text x="0" y="-12" text-anchor="middle" style="font-size:18px">咕咕咕</text></g>' +
      '<g class="scene-cluck" data-cluck-for="chick1"><rect x="-34" y="-30" width="68" height="27" rx="13"/><path d="M-6 0 0 8 6 0Z"/><text x="0" y="-11" text-anchor="middle" style="font-size:15px">叽叽</text></g>' +
      '</svg>';
  }

  /* ------------------------------------------------------------------------
     总览页横幅：牧场全景
     ------------------------------------------------------------------------ */
  function panorama() {
    const p = 'pn';
    let fence = '';
    for (let x = 34; x <= 790; x += 56) {
      fence += '<rect x="' + (x - 3.5) + '" y="268" width="7" height="46" rx="2" fill="#E5CF9F"/><rect x="' + (x - 3.5) + '" y="268" width="2.5" height="46" rx="1" fill="#FBEDD0"/>';
    }
    fence += '<path d="M8 282H792M8 298H792" stroke="#EAD6AD" stroke-width="7"/><path d="M8 279.5H792M8 295.5H792" stroke="#FBF0D8" stroke-width="2" opacity=".8"/>';

    const flowers = [[46, 344, .8], [92, 360, .65], [246, 356, .62], [318, 360, .55], [530, 350, .64], [706, 356, .6], [770, 344, .7]].map(function (f) {
      return '<g transform="translate(' + f[0] + ' ' + f[1] + ') scale(' + f[2] + ')"><path d="M0 0V-26" stroke="#4F7D46" stroke-width="2.4"/><g transform="translate(0 -30)">' +
        [0, 60, 120, 180, 240, 300].map(function (a) { return '<ellipse cx="0" cy="-7" rx="3.8" ry="6.6" fill="#FFF9EC" transform="rotate(' + a + ')"/>'; }).join('') +
        '<circle r="4.4" fill="#E1A43B"/></g></g>';
    }).join('');

    return '' +
      '<svg class="pano-svg" viewBox="0 0 800 390" preserveAspectRatio="xMidYMax slice" role="img" aria-label="青禾牧场全景插画：谷仓、果树、篱笆和散步的鸡群">' +
      '<defs>' +
        chickenDefs(p) +
        '<linearGradient id="pn-sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7E6C5"/><stop offset=".55" stop-color="#EFE7CF"/><stop offset="1" stop-color="#CFE1DA"/></linearGradient>' +
        '<radialGradient id="pn-sun" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#FFE19A" stop-opacity=".9"/><stop offset="1" stop-color="#FFE19A" stop-opacity="0"/></radialGradient>' +
        '<linearGradient id="pn-ground" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D7DFA6"/><stop offset=".35" stop-color="#AFC87F"/><stop offset="1" stop-color="#789B57"/></linearGradient>' +
        '<linearGradient id="pn-leafA" x1="0" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#9CBF6C"/><stop offset="1" stop-color="#3F7849"/></linearGradient>' +
        '<linearGradient id="pn-leafB" x1="0" y1="0" x2=".8" y2="1"><stop offset="0" stop-color="#B6D27E"/><stop offset="1" stop-color="#5A9157"/></linearGradient>' +
        '<linearGradient id="pn-wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7E7C6"/><stop offset="1" stop-color="#E6CDA0"/></linearGradient>' +
        '<linearGradient id="pn-roof" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#DB7B4F"/><stop offset="1" stop-color="#B45030"/></linearGradient>' +
      '</defs>' +
      '<rect width="800" height="390" fill="url(#pn-sky)"/>' +
      '<circle cx="652" cy="78" r="96" fill="url(#pn-sun)"/><circle cx="652" cy="78" r="32" fill="#F8D98D"/><circle cx="652" cy="78" r="24" fill="#FBE5AC" opacity=".85"/>' +
      '<g fill="#FFF9EB" opacity=".82"><g transform="translate(484 62) scale(.55)"><ellipse cx="0" cy="16" rx="72" ry="20"/><circle cx="-34" cy="2" r="25"/><circle cx="4" cy="-12" r="35"/><circle cx="46" cy="3" r="24"/></g></g>' +
      '<g fill="#FFF9EB" opacity=".7"><g transform="translate(170 54) scale(.42)"><ellipse cx="0" cy="16" rx="72" ry="20"/><circle cx="-34" cy="2" r="25"/><circle cx="4" cy="-12" r="35"/><circle cx="46" cy="3" r="24"/></g></g>' +
      '<path d="M0 226C120 170 230 190 340 222 450 254 520 186 640 190 720 193 770 214 800 204V390H0Z" fill="#B5CAB2"/>' +
      '<path d="M0 258C110 224 220 246 330 262 450 280 560 228 680 244 740 252 780 246 800 240V390H0Z" fill="#9CB999"/>' +

      // 远处树列
      '<g opacity=".95">' +
        [[68, 236, 24, 30, '#8DB274'], [304, 224, 26, 36, '#84AC70'], [350, 228, 20, 28, '#99BB7C'], [698, 232, 28, 36, '#8BB073'], [746, 224, 24, 34, '#9ABE7E']].map(function (t) {
          return '<circle cx="' + t[0] + '" cy="' + t[1] + '" r="' + t[2] + '" fill="' + t[4] + '"/><rect x="' + (t[0] - 2.5) + '" y="' + (t[1] + t[2] - 5) + '" width="5" height="' + t[3] + '" fill="#80603F"/>';
        }).join('') +
      '</g>' +

      // 左侧大树
      '<g>' +
        '<path d="M74 322C76 286 82 258 78 226 76 210 90 208 94 224 98 258 92 288 102 322Z" fill="#7A5137"/>' +
        '<circle cx="52" cy="186" r="56" fill="url(#' + p + '-leafA)"/><circle cx="104" cy="162" r="50" fill="url(#' + p + '-leafB)"/><circle cx="128" cy="212" r="38" fill="url(#' + p + '-leafA)"/><circle cx="62" cy="228" r="30" fill="#427A4B" opacity=".7"/>' +
        '<g fill="#D2623A"><circle cx="50" cy="196" r="4.2"/><circle cx="100" cy="174" r="4"/><circle cx="122" cy="222" r="3.8"/><circle cx="78" cy="140" r="3.4"/></g>' +
      '</g>' +

      // 谷仓（复用登录场景造型并缩放）
      '<g transform="translate(10 -102) scale(.72)">' +
        '<ellipse cx="800" cy="589" rx="136" ry="13" fill="#41603F" opacity=".3"/>' +
        '<path d="M706 586V462L798 398 890 462V586Z" fill="url(#' + p + '-wall)" stroke="#B08E62" stroke-width="2.4"/>' +
        '<path d="M682 470 790 390 800 401 700 478Z" fill="url(#' + p + '-roof)"/>' +
        '<path d="M800 401 798 390 910 470 892 478Z" fill="#A8482C"/>' +
        '<rect x="780" y="360" width="36" height="34" fill="#F4E2BE" stroke="#B08E62" stroke-width="2.4"/>' +
        '<path d="M772 360 798 338 824 360Z" fill="#B55232"/><rect x="790" y="369" width="16" height="18" fill="#6B422B"/>' +
        '<path d="M775 483V458L798 442 821 458V483Z" fill="#73482E" stroke="#F0D9AE" stroke-width="3.4"/>' +
        '<path d="M775 483 821 442M821 483 775 442" stroke="#F0D9AE" stroke-width="2.8" opacity=".85"/>' +
        '<rect x="752" y="508" width="92" height="78" fill="#6C4129" stroke="#F1DDBA" stroke-width="4.5"/>' +
        '<path d="M798 508V586M752 547H844M760 516 790 547M836 516 806 547" stroke="#F1DDBA" stroke-width="2.8" opacity=".85" fill="none"/>' +
        '<g fill="#58757B" stroke="#F1DDBA" stroke-width="3.4"><rect x="720" y="520" width="19" height="23"/><rect x="857" y="520" width="19" height="23"/></g>' +
      '</g>' +

      // 右侧果树
      '<g>' +
        '<path d="M724 318C722 288 726 266 722 244 720 228 736 226 740 242 744 268 738 290 748 318Z" fill="#7A5137"/>' +
        '<circle cx="712" cy="212" r="46" fill="url(#' + p + '-leafA)"/><circle cx="756" cy="198" r="42" fill="url(#' + p + '-leafB)"/><circle cx="774" cy="240" r="34" fill="url(#' + p + '-leafA)"/>' +
        '<g fill="#D2623A"><circle cx="700" cy="216" r="4"/><circle cx="746" cy="196" r="3.8"/><circle cx="770" cy="238" r="3.6"/><circle cx="732" cy="166" r="3.2"/></g>' +
      '</g>' +

      // 草地与小路
      '<path d="M0 290C120 272 230 288 350 278 490 266 620 286 800 268V390H0Z" fill="url(#' + p + '-ground)"/>' +
      '<path d="M0 318C180 302 360 324 540 308 660 298 740 312 800 304V390H0Z" fill="#A5C078" opacity=".36"/>' +
      '<path d="M590 284C580 304 552 318 520 338 498 352 480 370 468 390H516C528 372 548 356 574 342 602 326 622 306 630 284Z" fill="#EBD6A6" opacity=".9"/>' +
      fence +
      '<g fill="#4C7748">' +
        '<path d="M0 390V362C34 348 64 354 88 390ZM142 390C150 366 174 358 196 378 198 382 198 386 196 390Z"/>' +
        '<path d="M292 390C300 370 322 366 340 384 342 386 342 388 342 390ZM650 390C660 368 684 364 702 382 706 386 706 390 706 390ZM744 390C754 370 776 366 798 384V390Z"/>' +
      '</g>' +
      '<g fill="#5F8A50"><path d="M120 390C130 368 150 364 166 382 168 386 168 390 168 390ZM214 390C220 374 236 372 248 386V390ZM614 390C622 372 642 368 656 384V390Z"/></g>' +
      flowers +

      // 鸡群
      '<g transform="translate(352 358) scale(.94)">' + roosterArt(p) + '</g>' +
      '<g transform="translate(486 356) scale(-.74 .74)">' + henArt(p) + '</g>' +
      '<g transform="translate(668 342) scale(-.62 .62)">' + henArt(p) + '</g>' +
      '<g transform="translate(534 362) scale(-.78 .78)">' + chickArt(p) + '</g>' +
      '<g transform="translate(586 368) scale(-.62 .62)">' + chickArt(p) + '</g>' +
      '</svg>';
  }

  window.ART = {
    icon: icon,
    hydrateIcons: hydrateIcons,
    brandMark: brandMark,
    loginScene: loginScene,
    panorama: panorama,
    roosterArt: roosterArt,
    henArt: henArt,
    chickArt: chickArt
  };
})();
