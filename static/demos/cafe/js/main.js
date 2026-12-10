(function () {
  'use strict';

  var $ = function (selector, scope) { return (scope || document).querySelector(selector); };
  var $$ = function (selector, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(selector)); };
  var cartKey = 'saffron_co_concept_cart_v1';
  var whatsappPlaceholder = '910000000000'; // Replace with the café's WhatsApp number before launch.
  var items = [
    {id:'flat-white',name:'Little Flat White',category:'coffee',description:'Velvety espresso with softly textured milk.',price:190,art:'cup'},
    {id:'filter-coffee',name:'Slow Morning Filter',category:'coffee',description:'A smooth, easy-drinking house-style pour.',price:160,art:'filter'},
    {id:'iced-latte',name:'Sunny Iced Latte',category:'coffee',description:'Chilled espresso, milk and a little sunshine.',price:210,art:'iced'},
    {id:'masala-toast',name:'Cheesy Masala Toast',category:'snacks',description:'Toasty bread, warming spice and melty cheese.',price:180,art:'toast'},
    {id:'corn-cups',name:'Chilli Lime Corn Cups',category:'snacks',description:'Sweet corn with a bright, tangy kick.',price:140,art:'corn'},
    {id:'banana-bread',name:'Warm Banana Bread',category:'snacks',description:'A soft slice for a very good tea break.',price:150,art:'bread'},
    {id:'brownie',name:'Fudgy Cocoa Brownie',category:'desserts',description:'A rich little square with a crackly top.',price:170,art:'brownie'},
    {id:'lemon-cake',name:'Sunny Lemon Cake',category:'desserts',description:'Soft cake with a cheerful citrus finish.',price:190,art:'cake'},
    {id:'cookie',name:'Chunky Choco Cookie',category:'desserts',description:'Golden edges, soft middle, generous chocolate.',price:120,art:'cookie'}
  ];
  var specials = [
    {name:'Monday Mocha',description:'Start the week with a mellow cocoa-kissed coffee.',price:220},
    {name:'Tuesday Toastie',description:'A warm, cheesy toastie for a midweek pause.',price:210},
    {name:'Wednesday Brownie',description:'A fudgy cocoa square to make Wednesday sweeter.',price:170},
    {name:'Thursday Iced Latte',description:'A cool, creamy coffee for an almost-Friday mood.',price:210},
    {name:'Friday Lemon Cake',description:'A sunny slice to ease you into the weekend.',price:190},
    {name:'Saturday Cookie',description:'A chunky chocolate cookie made for a slow Saturday.',price:120},
    {name:'Sunday Filter',description:'Take it easy with a smooth, slow-poured cup.',price:160}
  ];
  function readCart() {
    try {
      var parsed = JSON.parse(localStorage.getItem(cartKey));
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {};
      Object.keys(parsed).forEach(function (id) {
        if (!items.some(function (item) { return item.id === id; }) || !Number.isInteger(parsed[id]) || parsed[id] < 1) delete parsed[id];
      });
      return parsed;
    } catch (error) { return {}; }
  }
  var cart = readCart();
  function persistCart() {
    try { localStorage.setItem(cartKey, JSON.stringify(cart)); } catch (error) { announce('Browser storage is unavailable. Your sample order may not persist.'); }
    renderOrder();
    renderMenu();
  }
  function money(amount) { return '₹' + Number(amount || 0).toLocaleString('en-IN'); }
  function announce(message) {
    var status = $('#siteStatus');
    if (!status) { status = document.createElement('p'); status.id = 'siteStatus'; status.className = 'sr-only'; status.setAttribute('role', 'status'); status.setAttribute('aria-live', 'polite'); document.body.appendChild(status); }
    status.textContent = '';
    window.setTimeout(function () { status.textContent = message; }, 20);
  }

  // Menu tabs and search work together; cards can also be added to the shared sample cart.
  var activeCategory = ['coffee','snacks','desserts'].indexOf(window.location.hash.slice(1)) >= 0 ? window.location.hash.slice(1) : 'coffee';
  $$('[data-menu-tab]').forEach(function (tab) {
    var selected = tab.dataset.menuTab === activeCategory;
    tab.classList.toggle('active', selected);
    tab.setAttribute('aria-selected', String(selected));
  });
  function renderMenu() {
    var host = $('#menuItems');
    if (!host) return;
    var query = ($('#menuSearch') ? $('#menuSearch').value : '').trim().toLowerCase();
    var shown = items.filter(function (item) {
      return item.category === activeCategory && (!query || (item.name + ' ' + item.description).toLowerCase().indexOf(query) !== -1);
    });
    host.textContent = '';
    shown.forEach(function (item) {
      var card = document.createElement('article'); card.className = 'menu-item';
      var art = document.createElement('span'); art.className = 'menu-item-art menu-art-' + item.art; art.setAttribute('aria-hidden', 'true');
      var copy = document.createElement('div'); copy.className = 'menu-item-copy';
      var title = document.createElement('h3'); title.textContent = item.name;
      var description = document.createElement('p'); description.textContent = item.description;
      var price = document.createElement('strong'); price.className = 'menu-price'; price.textContent = money(item.price) + ' · sample';
      copy.append(title, description, price);
      var add = document.createElement('button'); add.type = 'button'; add.className = 'add-to-order'; add.dataset.addItem = item.id; add.setAttribute('aria-label', 'Add ' + item.name + ' to sample order'); add.textContent = cart[item.id] ? 'Add another · ' + cart[item.id] + ' in order' : 'Add to order';
      card.append(art, copy, add); host.appendChild(card);
    });
    var empty = $('#emptyMenu'); if (empty) empty.hidden = shown.length > 0;
    var intro = $('#menuIntro'); if (intro) intro.textContent = ({coffee:'A good cup, made for taking your time.',snacks:'A little something to tide you over.',desserts:'Save a little room for the sweet stuff.'})[activeCategory];
  }
  $$('[data-menu-tab]').forEach(function (tab) {
    tab.addEventListener('click', function () {
      activeCategory = tab.dataset.menuTab;
      $$('[data-menu-tab]').forEach(function (other) { var selected = other === tab; other.classList.toggle('active', selected); other.setAttribute('aria-selected', String(selected)); });
      renderMenu();
    });
  });
  var menuSearch = $('#menuSearch'); if (menuSearch) menuSearch.addEventListener('input', renderMenu);
  document.addEventListener('click', function (event) {
    var add = event.target.closest('[data-add-item]');
    if (!add) return;
    var id = add.dataset.addItem;
    if (!items.some(function (item) { return item.id === id; })) return;
    cart[id] = (cart[id] || 0) + 1; persistCart(); announce('Added to your sample order.');
  });

  // Order summary and quantity controls share the same local-only cart as menu tabs.
  function renderOrder() {
    var host = $('#orderCart');
    if (!host) { renderMenuButtonsOnly(); return; }
    host.textContent = '';
    var chosen = items.filter(function (item) { return cart[item.id]; });
    var total = 0;
    chosen.forEach(function (item) {
      var quantity = cart[item.id]; total += item.price * quantity;
      var row = document.createElement('article'); row.className = 'order-line';
      var details = document.createElement('div'); details.className = 'order-line-details';
      var name = document.createElement('strong'); name.textContent = item.name;
      var price = document.createElement('span'); price.textContent = money(item.price) + ' each · sample'; details.append(name, price);
      var controls = document.createElement('div'); controls.className = 'quantity-controls';
      var minus = document.createElement('button'); minus.type = 'button'; minus.dataset.changeQty = 'minus'; minus.dataset.id = item.id; minus.setAttribute('aria-label', 'Remove one ' + item.name); minus.textContent = '−';
      var qty = document.createElement('span'); qty.textContent = quantity; qty.setAttribute('aria-label', 'Quantity ' + quantity);
      var plus = document.createElement('button'); plus.type = 'button'; plus.dataset.changeQty = 'plus'; plus.dataset.id = item.id; plus.setAttribute('aria-label', 'Add one ' + item.name); plus.textContent = '+';
      controls.append(minus, qty, plus); row.append(details, controls); host.appendChild(row);
    });
    var empty = $('#orderEmpty'); if (empty) empty.hidden = chosen.length > 0;
    var totalNode = $('#orderTotal'); if (totalNode) totalNode.textContent = money(total);
    updateWhatsApp(chosen, total);
    renderMenuButtonsOnly();
  }
  function renderMenuButtonsOnly() {
    $$('[data-add-item]').forEach(function (button) {
      var quantity = cart[button.dataset.addItem] || 0;
      var item = items.find(function (candidate) { return candidate.id === button.dataset.addItem; });
      if (item) button.textContent = quantity ? 'Add another · ' + quantity + ' in order' : 'Add to order';
    });
  }
  function updateWhatsApp(chosen, total) {
    var link = $('#whatsappOrder'); if (!link) return;
    var hasItems = chosen.length > 0;
    link.setAttribute('aria-disabled', String(!hasItems));
    if (!hasItems) { link.href = '#'; return; }
    var name = ($('#pickupName') && $('#pickupName').value.trim()) || 'Guest';
    var lines = chosen.map(function (item) { return '• ' + cart[item.id] + ' × ' + item.name + ' — ' + money(item.price * cart[item.id]); });
    var message = 'Hi Saffron & Co.! I would like to request this sample order:\n' + lines.join('\n') + '\nSample total: ' + money(total) + '\nName: ' + name + '\n\nThis is a concept demo; please confirm availability and price.';
    link.href = 'https://wa.me/' + whatsappPlaceholder + '?text=' + encodeURIComponent(message);
  }
  var orderCart = $('#orderCart');
  if (orderCart) orderCart.addEventListener('click', function (event) {
    var button = event.target.closest('[data-change-qty]'); if (!button) return;
    var id = button.dataset.id;
    if (button.dataset.changeQty === 'plus') cart[id] = (cart[id] || 0) + 1;
    else if ((cart[id] || 0) > 1) cart[id] -= 1;
    else delete cart[id];
    persistCart();
  });
  var pickupName = $('#pickupName'); if (pickupName) pickupName.addEventListener('input', function () { renderOrder(); });
  var clear = $('#clearOrder'); if (clear) clear.addEventListener('click', function () { cart = {}; persistCart(); announce('Sample order cleared.'); });
  var whatsapp = $('#whatsappOrder'); if (whatsapp) whatsapp.addEventListener('click', function (event) { if (!Object.keys(cart).length) { event.preventDefault(); announce('Add a sample item before previewing the WhatsApp message.'); } });
  renderMenu();
  renderOrder();

  // Opening hours are calculated in India Standard Time regardless of the visitor's device zone.
  function updateHours() {
    var parts = new Intl.DateTimeFormat('en-GB', {timeZone:'Asia/Kolkata',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date());
    var hour = Number(parts.find(function (part) { return part.type === 'hour'; }).value);
    var minute = Number(parts.find(function (part) { return part.type === 'minute'; }).value);
    var minutes = hour * 60 + minute;
    var open = minutes >= 8 * 60 && minutes < 21 * 60;
    $$('[data-open-label]').forEach(function (node) { node.textContent = open ? 'Open now' : 'Closed right now'; });
    $$('[data-open-dot]').forEach(function (node) { node.classList.toggle('is-open', open); node.classList.toggle('is-closed', !open); });
    $$('[data-open-detail]').forEach(function (node) { node.textContent = open ? 'Come on in · closes at 9:00 pm IST' : 'Every day · opens at 8:00 am IST'; });
  }
  updateHours(); window.setInterval(updateHours, 60000);

  // Weekday special follows the current date in the café's local time zone.
  var weekday = new Intl.DateTimeFormat('en-US', {timeZone:'Asia/Kolkata',weekday:'long'}).format(new Date());
  var special = specials[['Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday'].indexOf(weekday)];
  if (special) {
    var nameNode = $('[data-special-name]'), priceNode = $('[data-special-price]'), descNode = $('[data-special-description]'), dayNode = $('[data-special-day]');
    if (nameNode) nameNode.textContent = special.name;
    if (priceNode) priceNode.textContent = money(special.price) + ' · sample';
    if (descNode) descNode.textContent = special.description;
    if (dayNode) dayNode.textContent = weekday + ' feels a little sweeter';
  }

  // Demo-only contact response; no data is sent or stored.
  var form = $('#contactForm');
  if (form) form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;
    var result = $('#contactResult');
    if (result) result.textContent = 'Thanks for stopping by! This is a preview only, so your message was not sent or saved.';
    form.reset();
  });

  // Small-screen navigation.
  var toggle = $('.nav-toggle'), nav = $('#siteNav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var expanded = toggle.getAttribute('aria-expanded') !== 'true';
      toggle.setAttribute('aria-expanded', String(expanded));
      toggle.setAttribute('aria-label', expanded ? 'Close navigation' : 'Open navigation');
      nav.classList.toggle('is-open', expanded);
    });
    nav.addEventListener('click', function (event) {
      if (!event.target.closest('a')) return;
      toggle.setAttribute('aria-expanded', 'false'); toggle.setAttribute('aria-label', 'Open navigation'); nav.classList.remove('is-open');
    });
  }
})();
