(function () {
  'use strict';
  var $ = function (selector, scope) { return (scope || document).querySelector(selector); };
  var $$ = function (selector, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(selector)); };
  var products = {
    'pendant-01': { id:'pendant-01', name:'Sample Pendant 01', category:'necklaces', price:24500, description:'A fine pendant form designed as a quiet everyday keepsake.', art:'art-pendant' },
    'ring-01': { id:'ring-01', name:'Sample Ring 01', category:'rings', price:32000, description:'A softly sculpted band with a single sample stone detail.', art:'art-ring' },
    'earrings-01': { id:'earrings-01', name:'Sample Earrings 01', category:'earrings', price:15500, description:'A pair of softly curved drops, imagined in polished warm gold.', art:'art-earrings' },
    'hoops-01': { id:'hoops-01', name:'Sample Hoops 01', category:'earrings', price:18500, description:'An open, airy hoop silhouette explored in a warm metal finish.', art:'art-hoops' }
  };
  var cartKey = 'aurelio_concept_cart_v1', wishKey = 'aurelio_concept_wishlist_v1';
  function readStore(key, fallback) { try { var v=JSON.parse(localStorage.getItem(key)); return v===null?fallback:v; } catch(e) { return fallback; } }
  function writeStore(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch(e) { announce('Browser storage is unavailable; this selection will not persist after this page.'); } }
  var cart = readStore(cartKey, {}), wishlist = readStore(wishKey, []);
  if (!cart || typeof cart!=='object' || Array.isArray(cart)) cart={};
  if (!Array.isArray(wishlist)) wishlist=[];
  wishlist=wishlist.filter(function(id,i){return products[id]&&wishlist.indexOf(id)===i;});
  Object.keys(cart).forEach(function(id){if(!products[id]||!Number.isInteger(cart[id])||cart[id]<1)delete cart[id];});

  function money(value) { return '₹' + Number(value||0).toLocaleString('en-IN'); }
  function announce(message) {
    var live=$('#demoStatus');
    if(!live){live=document.createElement('p');live.id='demoStatus';live.className='sr-only';live.setAttribute('role','status');live.setAttribute('aria-live','polite');document.body.appendChild(live);}
    live.textContent='';window.setTimeout(function(){live.textContent=message;},20);
  }
  function cardProduct(card) {
    if(!card)return null;
    var known=products[card.dataset.id];
    if(known)return known;
    return {id:card.dataset.id,name:card.dataset.name,category:card.dataset.category,price:Number(card.dataset.price),description:card.dataset.description||'',art:card.dataset.art||'art-pendant'};
  }
  function renderProductPage() {
    var page=$('[data-product-page]');if(!page)return;
    var requested=new URLSearchParams(location.search).get('item'),product=products[requested]||products[page.dataset.id]||products['pendant-01'];
    page.dataset.id=product.id;page.dataset.name=product.name;page.dataset.category=product.category;page.dataset.price=product.price;page.dataset.description=product.description;page.dataset.art=product.art;
    var parts=product.name.replace(/^Sample\s*/,'');$('#productNameSuffix').textContent=parts+'.';
    $('#productKind').textContent=product.category.slice(0,-1).replace(/^./,function(c){return c.toUpperCase();})+' · sample concept';
    $('#productPrice').textContent=money(product.price);$('#productDescription').textContent=product.description+' This is an illustrative sample design, not a real product.';
    $('#productReference').textContent='AJ · '+product.id.toUpperCase().replace(/-/g,'/');
    var art=$('.detail-art',page);art.className='detail-art product-art '+product.art;
    var source=$('[data-art-source="'+product.id+'"]');if(source){$$('svg',art).forEach(function(svg){svg.remove();});var svg=source.cloneNode(true);svg.removeAttribute('data-art-source');svg.setAttribute('role','img');svg.setAttribute('aria-label','Illustration of '+product.name);art.appendChild(svg);}
    var crumb=$('.breadcrumbs [aria-current="page"]');if(crumb)crumb.textContent=product.name;
    document.title=product.name+' — Aurelio Jewels Concept';
  }
  renderProductPage();
  $$('.product-card h3 a').forEach(function(link){var card=link.closest('[data-product-card]');if(card)link.href='product.html?item='+encodeURIComponent(card.dataset.id);});
  function getVisibleProduct(button) { return cardProduct(button.closest('[data-product-card]')) || activeQuickProduct; }
  function saveCart() { writeStore(cartKey,cart);renderCart(); }
  function addToCart(product) {
    if(!product||!products[product.id])return;
    cart[product.id]=(cart[product.id]||0)+1;saveCart();announce(product.name+' added to your concept bag.');openCart();
  }
  var drawer=$('#cartDrawer'), backdrop=$('.drawer-backdrop'), returnFocus=null;
  function renderCart() {
    var list=$('#cartItems'), empty=$('#cartEmpty'), total=0, count=0;
    if(!list)return;
    list.textContent='';
    Object.keys(cart).forEach(function(id){var p=products[id],qty=cart[id];if(!p)return;count+=qty;total+=p.price*qty;
      var row=document.createElement('article');row.className='cart-line';
      var thumb=document.createElement('div');thumb.className='cart-thumb '+p.art;thumb.setAttribute('aria-hidden','true');var shape=document.createElement('span');thumb.appendChild(shape);
      var copy=document.createElement('div');var title=document.createElement('h3');title.textContent=p.name;var price=document.createElement('p');price.textContent=money(p.price)+' · sample';
      var controls=document.createElement('div');controls.className='quantity';
      var minus=document.createElement('button');minus.type='button';minus.dataset.quantity='minus';minus.dataset.id=id;minus.setAttribute('aria-label','Remove one '+p.name);minus.textContent='−';
      var number=document.createElement('span');number.textContent=qty;
      var plus=document.createElement('button');plus.type='button';plus.dataset.quantity='plus';plus.dataset.id=id;plus.setAttribute('aria-label','Add one '+p.name);plus.textContent='+';
      controls.append(minus,number,plus);copy.append(title,price,controls);
      var remove=document.createElement('button');remove.className='remove-item';remove.type='button';remove.dataset.removeItem=id;remove.textContent='Remove';
      row.append(thumb,copy,remove);list.appendChild(row);
    });
    if(empty)empty.hidden=count>0;
    var totalEl=$('#cartTotal');if(totalEl)totalEl.textContent=money(total);
    $$('[data-cart-count]').forEach(function(el){el.textContent=count;});
    $$('[data-cart-open]').forEach(function(el){el.setAttribute('aria-label','Shopping bag, '+count+' '+(count===1?'item':'items'));});
  }
  function openCart() {
    if(!drawer)return;returnFocus=document.activeElement;drawer.classList.add('open');drawer.inert=false;drawer.setAttribute('aria-hidden','false');
    if(backdrop)backdrop.hidden=false;document.body.classList.add('cart-open');var close=$('[data-cart-close]',drawer);if(close)close.focus();
  }
  function closeCart() {
    if(!drawer)return;drawer.classList.remove('open');drawer.inert=true;drawer.setAttribute('aria-hidden','true');
    if(backdrop)backdrop.hidden=true;document.body.classList.remove('cart-open');if(returnFocus&&returnFocus.focus)returnFocus.focus();
  }
  $$('[data-cart-open]').forEach(function(button){button.addEventListener('click',openCart);});
  $$('[data-cart-close]').forEach(function(button){button.addEventListener('click',closeCart);});
  if(drawer)drawer.addEventListener('click',function(e){var q=e.target.closest('[data-quantity]');if(q){var id=q.dataset.id;if(q.dataset.quantity==='plus')cart[id]=(cart[id]||0)+1;else if((cart[id]||0)>1)cart[id]--;else delete cart[id];saveCart();return;}var remove=e.target.closest('[data-remove-item]');if(remove){delete cart[remove.dataset.removeItem];saveCart();announce('Sample item removed from your concept bag.');}});
  if(drawer)drawer.addEventListener('keydown',function(e){if(e.key==='Tab'){var focusable=$$('button:not(:disabled),a[href],input,select,textarea',drawer).filter(function(el){return el.offsetParent!==null;});if(!focusable.length)return;var first=focusable[0],last=focusable[focusable.length-1];if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}});
  renderCart();

  function renderWishlist() {
    $$('[data-wishlist-count]').forEach(function(el){el.textContent=wishlist.length;});
    $$('[data-wishlist-open]').forEach(function(el){el.setAttribute('aria-label','Wishlist, '+wishlist.length+' saved '+(wishlist.length===1?'item':'items'));});
    $$('[data-wishlist-toggle]').forEach(function(button){var product=getVisibleProduct(button);if(!product)return;var saved=wishlist.indexOf(product.id)!==-1;button.setAttribute('aria-pressed',String(saved));if(button.hasAttribute('aria-label'))button.setAttribute('aria-label',(saved?'Remove ':'Save ')+product.name+(saved?' from':' to')+' wishlist');});
    var list=$('#wishlistItems');if(!list)return;list.textContent='';
    if(!wishlist.length){var empty=document.createElement('p');empty.className='wishlist-empty';empty.textContent='No saved sample concepts yet.';list.appendChild(empty);return;}
    wishlist.forEach(function(id){var p=products[id];if(!p)return;var row=document.createElement('div');row.className='wishlist-row';var info=document.createElement('div');var name=document.createElement('strong');name.textContent=p.name;var price=document.createElement('span');price.textContent=money(p.price)+' · sample';info.append(name,price);var remove=document.createElement('button');remove.type='button';remove.className='text-link';remove.dataset.wishlistRemove=id;remove.textContent='Remove';row.append(info,remove);list.appendChild(row);});
  }
  var wishlistDialog=$('#wishlistDialog');
  $$('[data-wishlist-open]').forEach(function(button){button.addEventListener('click',function(){returnFocus=document.activeElement;renderWishlist();if(wishlistDialog&&wishlistDialog.showModal)wishlistDialog.showModal();});});
  $$('[data-wishlist-close]').forEach(function(button){button.addEventListener('click',function(){if(wishlistDialog&&wishlistDialog.open)wishlistDialog.close();if(returnFocus&&returnFocus.focus)returnFocus.focus();});});
  if(wishlistDialog)wishlistDialog.addEventListener('click',function(e){if(e.target===wishlistDialog)wishlistDialog.close();var remove=e.target.closest('[data-wishlist-remove]');if(remove){wishlist=wishlist.filter(function(id){return id!==remove.dataset.wishlistRemove;});writeStore(wishKey,wishlist);renderWishlist();announce('Sample concept removed from wishlist.');}});
  document.addEventListener('click',function(e){var button=e.target.closest('[data-wishlist-toggle]');if(!button)return;var product=getVisibleProduct(button);if(!product)return;var i=wishlist.indexOf(product.id);if(i<0){wishlist.push(product.id);announce(product.name+' saved to your wishlist.');}else{wishlist.splice(i,1);announce(product.name+' removed from your wishlist.');}writeStore(wishKey,wishlist);renderWishlist();});
  renderWishlist();

  var quickDialog=$('#quickView'), activeQuickProduct=null;
  function openQuickView(button) {
    var card=button.closest('[data-product-card]'), product=cardProduct(card);if(!product||!quickDialog)return;activeQuickProduct=product;
    $('#quickTitle').textContent=product.name;$('#quickPrice').textContent=money(product.price)+' · sample price';$('#quickDescription').textContent=product.description;
    var art=$('#quickArt');art.textContent='';var source=card.querySelector('.product-art'), wrapper=document.createElement('div');wrapper.className='product-art '+product.art;
    var stamp=document.createElement('span');stamp.className='sample-stamp';stamp.textContent='SAMPLE DESIGN';wrapper.appendChild(stamp);var illustration=source&&source.querySelector('svg');if(illustration)wrapper.appendChild(illustration.cloneNode(true));art.appendChild(wrapper);
    var detail=$('.quick-buttons a',quickDialog);if(detail)detail.href='product.html?item='+encodeURIComponent(product.id);
    if(quickDialog.showModal)quickDialog.showModal();
  }
  $$('[data-quick-view]').forEach(function(button){button.addEventListener('click',function(){openQuickView(button);});});
  $$('[data-quick-close]').forEach(function(button){button.addEventListener('click',function(){if(quickDialog&&quickDialog.open)quickDialog.close();});});
  if(quickDialog)quickDialog.addEventListener('click',function(e){if(e.target===quickDialog)quickDialog.close();});
  var quickAdd=$('#quickAdd');if(quickAdd)quickAdd.addEventListener('click',function(){if(activeQuickProduct)addToCart(activeQuickProduct);if(quickDialog&&quickDialog.open)quickDialog.close();});
  $$('[data-add-cart]').forEach(function(button){button.addEventListener('click',function(){var product=getVisibleProduct(button);if(product)addToCart(product);});});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&drawer&&drawer.classList.contains('open'))closeCart();});

  var menuToggle=$('.menu-toggle'), nav=$('.primary-nav');
  if(menuToggle&&nav){menuToggle.addEventListener('click',function(){var open=menuToggle.getAttribute('aria-expanded')!=='true';menuToggle.setAttribute('aria-expanded',String(open));menuToggle.setAttribute('aria-label',open?'Close menu':'Open menu');nav.classList.toggle('open',open);});nav.addEventListener('click',function(e){if(e.target.closest('a')){menuToggle.setAttribute('aria-expanded','false');menuToggle.setAttribute('aria-label','Open menu');nav.classList.remove('open');}});}

  var collectionGrid=$('#collectionGrid'), priceRange=$('#collectionPrice'), categoryInputs=$$('input[name="category"]');
  function applyCollectionFilters() {
    if(!collectionGrid)return;var selected=$('input[name="category"]:checked');var category=selected?selected.value:'all';var max=priceRange?Number(priceRange.value):50000;var visible=0;
    if(priceRange&&$('#collectionPriceValue'))$('#collectionPriceValue').textContent=money(max);
    $$('[data-product-card]',collectionGrid).forEach(function(card){var show=(category==='all'||card.dataset.category===category)&&Number(card.dataset.price)<=max;card.hidden=!show;if(show)visible++;});
    var count=$('#resultCount');if(count)count.textContent=visible+' sample '+(visible===1?'concept':'concepts');var none=$('#noResults');if(none)none.hidden=visible>0;
  }
  categoryInputs.forEach(function(input){input.addEventListener('change',applyCollectionFilters);});if(priceRange)priceRange.addEventListener('input',applyCollectionFilters);
  var reset=$('#resetFilters');if(reset)reset.addEventListener('click',function(){var all=$('input[name="category"][value="all"]');if(all)all.checked=true;if(priceRange)priceRange.value=priceRange.max;applyCollectionFilters();});
  if(collectionGrid){var query=new URLSearchParams(location.search), requested=Number(query.get('maxPrice'));if(priceRange&&requested){priceRange.value=Math.max(Number(priceRange.min),Math.min(Number(priceRange.max),requested));}applyCollectionFilters();}

  function renderGiftArt(kind) {
    var frame=$('#giftPreviewArt');if(!frame)return;frame.textContent='';var svg=document.createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('viewBox','0 0 200 220');svg.setAttribute('aria-hidden','true');
    function shape(tag,attrs){var node=document.createElementNS('http://www.w3.org/2000/svg',tag);Object.keys(attrs).forEach(function(k){node.setAttribute(k,attrs[k]);});svg.appendChild(node);}
    if(kind==='rings'){shape('ellipse',{cx:100,cy:130,rx:55,ry:72});shape('ellipse',{cx:100,cy:130,rx:33,ry:50,class:'cut'});shape('path',{d:'m81 61 19-29 19 29-19 21z'});}
    else if(kind==='earrings'){shape('path',{d:'M62 58c28 31 27 59 0 88-27-29-28-57 0-88Zm76 0c28 31 27 59 0 88-27-29-28-57 0-88Z'});shape('circle',{cx:62,cy:51,r:6});shape('circle',{cx:138,cy:51,r:6});}
    else{shape('path',{d:'M36 0c6 78 18 95 64 120 46-25 58-42 64-120'});shape('path',{d:'M100 94c27 31 31 55 0 95-31-40-27-64 0-95Z'});shape('circle',{cx:100,cy:142,r:8});}
    frame.appendChild(svg);
  }
  var budget=$('#giftBudget');
  if(budget){var value=$('#giftBudgetValue'),name=$('#giftPreviewName'),price=$('#giftPreviewPrice'),count=$('#giftMatchCount'),link=$('#giftMatchLink');
    function updateGift(){var max=Number(budget.value),matches=Object.keys(products).map(function(id){return products[id];}).filter(function(p){return p.price<=max;}).sort(function(a,b){return a.price-b.price;});if(value)value.textContent=money(max);if(link)link.href='collection.html?maxPrice='+max;
      if(!matches.length){if(name)name.textContent='No match in range';if(price)price.textContent='Lowest sample price: '+money(Math.min.apply(null,Object.keys(products).map(function(id){return products[id].price;})));if(count)count.textContent='Try a higher sample budget';var art=$('#giftPreviewArt');if(art)art.hidden=true;return;}
      var chosen=matches[matches.length-1];if(name)name.textContent=chosen.name;if(price)price.textContent=money(chosen.price)+' · sample price';if(count)count.textContent=matches.length+' sample '+(matches.length===1?'concept':'concepts')+' within your range';var preview=$('#giftPreview');if(preview)preview.dataset.kind=chosen.category;var matchArt=$('#giftPreviewArt');if(matchArt)matchArt.hidden=false;renderGiftArt(chosen.category);
    }
    budget.addEventListener('input',updateGift);updateGift();
  }

  var contactForm=$('#contactForm');if(contactForm)contactForm.addEventListener('submit',function(e){e.preventDefault();var result=$('#formResult');if(!contactForm.reportValidity())return;if(result)result.textContent='Demo complete — no message was sent or stored. This form is for preview only.';contactForm.reset();});
})();
