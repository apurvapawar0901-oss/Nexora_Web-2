(function () {
  'use strict';
  var $ = function (selector, scope) { return (scope || document).querySelector(selector); };
  var $$ = function (selector, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(selector)); };
  var storageKey = 'kaveri_naturals_concept_cart_v1';
  var shippingThreshold = 1500, sampleShipping = 90;
  var products = [
    {id:'tulsi-cleanser',name:'Tulsi & Oat Cleanser',kind:'Gentle face wash',price:480,skin:['dry','combination','sensitive'],concerns:['comfort','dryness'],description:'A gentle, rinse-off cleanser concept for an unhurried daily routine.',ingredients:[['Oat extract','An illustrative ingredient highlight included to show how an ingredient note could be presented.'],['Tulsi leaf','A sample botanical detail. Actual ingredient sourcing and product suitability would need verified information.'],['Glycerin','Shown here as a sample humectant highlight; no performance claim is made.']],art:'cleanser'},
    {id:'rose-mist',name:'Rose Water Face Mist',kind:'Refreshing face mist',price:390,skin:['dry','oily','combination','sensitive'],concerns:['comfort','dullness'],description:'A light mist concept designed as a refreshing pause in a simple routine.',ingredients:[['Rose water','An illustrative botanical highlight. This demo does not represent a real formula.'],['Aloe extract','A sample ingredient note; individual sensitivities can vary.'],['Green tea','Shown as an illustrative botanical detail, not a product claim.']],art:'mist'},
    {id:'saffron-serum',name:'Saffron Glow Serum',kind:'Lightweight serum',price:790,skin:['dry','combination'],concerns:['dullness','texture'],description:'A lightweight serum concept with a softly layered, simple-routine feel.',ingredients:[['Saffron extract','Illustrative highlight only. No brightening or treatment result is promised.'],['Hyaluronic acid','Sample ingredient information; formula concentration and suitability are not specified.'],['Aloe extract','An illustrative botanical detail.']],art:'serum'},
    {id:'aloe-gel',name:'Aloe & Cucumber Gel',kind:'Cooling gel moisturiser',price:560,skin:['oily','combination','sensitive'],concerns:['comfort','texture'],description:'A fresh gel moisturiser concept for a light-feeling routine.',ingredients:[['Aloe','A sample botanical highlight; real products may vary in formula and suitability.'],['Cucumber extract','Included as illustrative ingredient copy, not a cooling or medical claim.'],['Glycerin','A sample ingredient note.']],art:'gel'},
    {id:'shea-balm',name:'Shea & Mango Body Balm',kind:'Rich body moisturiser',price:680,skin:['dry','sensitive'],concerns:['dryness','comfort'],description:'A richer body-balm concept for a comforting, considered ritual.',ingredients:[['Shea butter','Sample ingredient highlight. This concept does not claim to treat a skin condition.'],['Mango butter','Illustrative botanical detail; sensitivity can differ from person to person.'],['Sunflower oil','Sample ingredient note, not a formula or safety guarantee.']],art:'balm'},
    {id:'neem-polish',name:'Neem & Clay Face Polish',kind:'Rinse-off exfoliant concept',price:520,skin:['oily'],concerns:['texture'],description:'An exfoliant concept included for demonstration. Exfoliating products may not suit everyone.',ingredients:[['Neem leaf','An illustrative ingredient highlight, not a claim about results.'],['Kaolin clay','Sample ingredient copy. The amount and finished formula are not specified.'],['Oat powder','A sample ingredient detail; individual skin sensitivities can vary.']],art:'polish'}
  ];
  var cart = readCart();
  function readCart() {
    try {
      var saved = JSON.parse(localStorage.getItem(storageKey));
      if (!saved || typeof saved !== 'object' || Array.isArray(saved)) return {};
      Object.keys(saved).forEach(function (id) { if (!products.some(function (p) { return p.id === id; }) || !Number.isInteger(saved[id]) || saved[id] < 1) delete saved[id]; });
      return saved;
    } catch (error) { return {}; }
  }
  function money(value) { return '₹' + Number(value || 0).toLocaleString('en-IN'); }
  function announce(text) {
    var live = $('#storeStatus');
    if (!live) { live = document.createElement('p'); live.id = 'storeStatus'; live.className = 'sr-only'; live.setAttribute('role','status'); live.setAttribute('aria-live','polite'); document.body.appendChild(live); }
    live.textContent = ''; window.setTimeout(function () { live.textContent = text; }, 20);
  }
  function getProduct(id) { return products.find(function (p) { return p.id === id; }); }
  function subtotal() { return Object.keys(cart).reduce(function (sum, id) { var p=getProduct(id); return sum+(p?p.price*cart[id]:0); },0); }
  function shippingCost(total) { return total === 0 || total >= shippingThreshold ? 0 : sampleShipping; }
  function cartCount() { return Object.keys(cart).reduce(function (n,id) { return n+(cart[id]||0); },0); }
  function saveCart() {
    try { localStorage.setItem(storageKey, JSON.stringify(cart)); } catch (error) { announce('Browser storage is unavailable. Your sample bag may not persist.'); }
    renderShared();
  }

  // Shared product cards are built with text nodes and local CSS illustrations.
  function productCard(product, compact) {
    var card = document.createElement('article'); card.className = 'product-card';
    var artLink = document.createElement('a'); artLink.href = 'product.html?item=' + encodeURIComponent(product.id); artLink.className = 'product-art art-' + product.art; artLink.setAttribute('aria-label','View ' + product.name);
    var blob = document.createElement('span'); blob.className = 'product-blob'; blob.setAttribute('aria-hidden','true');
    var jar = document.createElement('span'); jar.className = 'product-jar'; jar.setAttribute('aria-hidden','true'); var lid = document.createElement('i'); var label = document.createElement('b'); label.textContent = 'K'; jar.append(lid,label); artLink.append(blob,jar);
    var kind = document.createElement('p'); kind.className='product-kind'; kind.textContent=product.kind.toUpperCase()+' · SAMPLE';
    var name = document.createElement('h3'); var nameLink=document.createElement('a'); nameLink.href=artLink.href; nameLink.textContent=product.name; name.appendChild(nameLink);
    var price=document.createElement('p');price.className='product-price';price.textContent=money(product.price)+' ';var sample=document.createElement('small');sample.textContent='sample price';price.appendChild(sample);
    var actions=document.createElement('div');actions.className='product-actions';var detail=document.createElement('a');detail.href=artLink.href;detail.className='text-link';detail.textContent='View details ↗';
    var add=document.createElement('button');add.type='button';add.className='add-button';add.dataset.addProduct=product.id;add.textContent=cart[product.id]?'Add another · '+cart[product.id]+' in bag':'Add to bag';add.setAttribute('aria-label','Add '+product.name+' to sample bag');actions.append(detail,add);
    var info=document.createElement('div');info.className='product-info';info.append(kind,name,price,actions);card.append(artLink,info);if(compact)card.classList.add('compact-card');return card;
  }
  function renderCardHost(selector, list, compact) { var host=$(selector);if(!host)return;host.textContent='';list.forEach(function(p){host.appendChild(productCard(p,compact));}); }
  renderCardHost('#featuredProducts', products.slice(0,3), false);
  function renderShop() {
    var host=$('#shopProducts');if(!host)return;
    var skin=$('#skinFilter').value, concern=$('#concernFilter').value, max=Number($('#priceFilter').value), sort=$('#sortFilter').value;
    var results=products.filter(function(p){return (skin==='all'||p.skin.indexOf(skin)!==-1)&&(concern==='all'||p.concerns.indexOf(concern)!==-1)&&p.price<=max;});
    if(sort==='price-asc')results.sort(function(a,b){return a.price-b.price;});else if(sort==='price-desc')results.sort(function(a,b){return b.price-a.price;});else if(sort==='name')results.sort(function(a,b){return a.name.localeCompare(b.name);});
    host.textContent='';results.forEach(function(p){host.appendChild(productCard(p,false));});
    var count=$('#resultsCount');if(count)count.textContent=results.length+' sample '+(results.length===1?'concept':'concepts');var empty=$('#noProducts');if(empty)empty.hidden=results.length>0;
    var output=$('#priceOutput');if(output)output.textContent=money(max);
  }
  ['skinFilter','concernFilter','priceFilter','sortFilter'].forEach(function(id){var node=document.getElementById(id);if(node)node.addEventListener(id==='priceFilter'?'input':'change',renderShop);});
  var resetFilters=$('#resetFilters');if(resetFilters)resetFilters.addEventListener('click',function(){$('#skinFilter').value='all';$('#concernFilter').value='all';$('#priceFilter').value=$('#priceFilter').max;$('#sortFilter').value='featured';renderShop();});
  renderShop();

  // Sample product details and expandable ingredient notes.
  var detail=$('#productDetail');
  if(detail){
    var requested=new URLSearchParams(location.search).get('item'),product=getProduct(requested)||products[0];
    document.title=product.name+' — Kaveri Naturals Concept';$('#productName').textContent=product.name;$('#productType').textContent=product.kind.toUpperCase()+' · SAMPLE CONCEPT';$('#productPrice').innerHTML=money(product.price)+' <small>sample price</small>';$('#productDescription').textContent=product.description+' These sample details are illustrative and do not describe a real product.';
    $('#detailArt').classList.add('art-'+product.art);$('#detailArt').setAttribute('aria-label','Illustration of sample product '+product.name);
    $('#addProduct').dataset.addProduct=product.id;
    var ingredients=$('#ingredientHighlights');product.ingredients.forEach(function(entry){var d=document.createElement('details');d.className='ingredient-detail';var summary=document.createElement('summary');summary.textContent=entry[0];var p=document.createElement('p');p.textContent=entry[1];d.append(summary,p);ingredients.appendChild(d);});
    renderCardHost('#relatedProducts',products.filter(function(p){return p.id!==product.id;}).slice(0,3),true);
  }

  // Five-step preference quiz: the result is a catalogue match, never a diagnosis.
  var questions=[
    {title:'How does your skin usually feel?',key:'skin',answers:[['dry','Often feels dry'],['oily','Often feels oily'],['combination','A mix of both'],['sensitive','Can feel easily unsettled'],['unsure','I am not sure']]},
    {title:'What would you like your routine to focus on?',key:'concern',answers:[['dryness','A comfortable, moisturised feel'],['dullness','A fresh-looking routine'],['comfort','Keeping things simple and gentle'],['texture','A smoother-feeling routine'],['unsure','Just exploring']]},
    {title:'What texture do you tend to enjoy?',key:'texture',answers:[['light','Light and quick to absorb'],['rich','Rich and comforting'],['mist','Watery and refreshing'],['simple','A simple cleanser or basic step'],['unsure','No preference']]},
    {title:'How many steps feel right for you?',key:'steps',answers:[['few','Just one or two'],['some','A few considered steps'],['explore','I am still exploring']]},
    {title:'Any ingredient preference for this demo?',key:'preference',answers:[['botanical','Botanical-style sample notes'],['unscented','Keep scent out of the conversation'],['none','No preference'],['unsure','Not sure yet']]}
  ];
  var quizAnswers={},quizIndex=0,quizQuestion=$('#quizQuestion'),quizOptions=$('#quizOptions'),quizResult=$('#quizResult');
  function renderQuiz(){if(!quizQuestion||!quizOptions)return;var q=questions[quizIndex];quizQuestion.textContent=q.title;$('#quizStepLabel').textContent='QUESTION '+(quizIndex+1)+' OF '+questions.length;$('#quizProgressBar').style.width=((quizIndex+1)/questions.length*100)+'%';quizOptions.textContent='';q.answers.forEach(function(answer){var b=document.createElement('button');b.type='button';b.className='quiz-option';b.textContent=answer[1];b.addEventListener('click',function(){quizAnswers[q.key]=answer[0];if(quizIndex<questions.length-1){quizIndex++;renderQuiz();$('.quiz-option',quizOptions).focus();}else showQuizResult();});quizOptions.appendChild(b);});}
  function recommendations(){return products.map(function(p){var score=0;if(quizAnswers.skin&&quizAnswers.skin!=='unsure'&&p.skin.indexOf(quizAnswers.skin)!==-1)score+=2;if(quizAnswers.concern&&quizAnswers.concern!=='unsure'&&p.concerns.indexOf(quizAnswers.concern)!==-1)score+=2;if(quizAnswers.texture==='light'&&(p.art==='gel'||p.art==='serum'||p.art==='mist'))score++;if(quizAnswers.texture==='rich'&&p.art==='balm')score++;if(quizAnswers.texture==='mist'&&p.art==='mist')score++;if(quizAnswers.texture==='simple'&&p.art==='cleanser')score++;if(quizAnswers.steps==='few'&&(p.art==='cleanser'||p.art==='balm'))score++;if(quizAnswers.preference==='botanical'&&p.ingredients.some(function(x){return /leaf|rose|aloe|saffron|cucumber|neem/i.test(x[0]);}))score++;if(quizAnswers.preference==='unscented'&&p.art==='mist')score--;return {product:p,score:score};}).sort(function(a,b){return b.score-a.score||a.product.price-b.product.price;}).slice(0,2).map(function(x){return x.product;});}
  function showQuizResult(){quizQuestion.hidden=true;quizOptions.hidden=true;quizResult.hidden=false;$('#quizResultText').textContent='Based on your preferences, these sample catalogue items may be interesting to explore. This is not a skin assessment or treatment recommendation, and a match does not mean a product will suit you. Check real ingredient labels and ask a qualified professional about personal concerns.';var host=$('#quizProducts');host.textContent='';recommendations().forEach(function(p){var row=document.createElement('article');row.className='quiz-match';var copy=document.createElement('div');var title=document.createElement('strong');title.textContent=p.name;var desc=document.createElement('p');desc.textContent=p.kind+' · '+money(p.price)+' sample price';copy.append(title,desc);var link=document.createElement('a');link.href='product.html?item='+encodeURIComponent(p.id);link.className='text-link';link.textContent='Explore ↗';row.append(copy,link);host.appendChild(row);});}
  if(quizQuestion&&quizOptions)renderQuiz();var restart=$('#restartQuiz');if(restart)restart.addEventListener('click',function(){quizAnswers={};quizIndex=0;quizQuestion.hidden=false;quizOptions.hidden=false;quizResult.hidden=true;renderQuiz();$('.quiz-option',quizOptions).focus();});

  function renderCartPage(){var host=$('#cartItems');if(!host)return;host.textContent='';var selected=products.filter(function(p){return cart[p.id];});selected.forEach(function(p){var row=document.createElement('article');row.className='cart-row';var art=document.createElement('span');art.className='cart-thumb art-'+p.art;art.setAttribute('aria-hidden','true');var info=document.createElement('div');info.className='cart-row-info';var link=document.createElement('a');link.href='product.html?item='+encodeURIComponent(p.id);link.textContent=p.name;var price=document.createElement('p');price.textContent=money(p.price)+' · sample';info.append(link,price);var qty=document.createElement('div');qty.className='quantity-controls';var minus=document.createElement('button');minus.type='button';minus.dataset.cartAction='minus';minus.dataset.id=p.id;minus.setAttribute('aria-label','Remove one '+p.name);minus.textContent='−';var number=document.createElement('span');number.textContent=cart[p.id];var plus=document.createElement('button');plus.type='button';plus.dataset.cartAction='plus';plus.dataset.id=p.id;plus.setAttribute('aria-label','Add one '+p.name);plus.textContent='+';qty.append(minus,number,plus);var remove=document.createElement('button');remove.type='button';remove.className='remove-item';remove.dataset.cartAction='remove';remove.dataset.id=p.id;remove.textContent='Remove';row.append(art,info,qty,remove);host.appendChild(row);});var empty=$('#emptyCart');if(empty)empty.hidden=selected.length>0;var total=subtotal(),shipping=shippingCost(total);var subtotalNode=$('#cartSubtotal'),shippingNode=$('#cartShipping'),totalNode=$('#cartTotal');if(subtotalNode)subtotalNode.textContent=money(total);if(shippingNode)shippingNode.textContent=shipping?money(shipping)+' · sample':(total?'Free':'—');if(totalNode)totalNode.textContent=money(total+shipping);var remaining=Math.max(0,shippingThreshold-total);var message=$('#shippingMessage'),fill=$('#shippingFill'),progress=$('#shippingProgress');if(message)message.textContent=!total?'Add sample products to see your shipping progress.':remaining?'Add '+money(remaining)+' more for sample free shipping.':'You reached the sample free-shipping threshold!';if(fill)fill.style.width=Math.min(100,total/shippingThreshold*100)+'%';if(progress)progress.setAttribute('aria-valuenow',String(Math.min(shippingThreshold,total)));var checkout=$('#checkoutLink');if(checkout){checkout.setAttribute('aria-disabled',String(!total));checkout.href=total?'checkout.html':'#';}}
  var cartHost=$('#cartItems');if(cartHost)cartHost.addEventListener('click',function(event){var button=event.target.closest('[data-cart-action]');if(!button)return;var id=button.dataset.id;if(button.dataset.cartAction==='plus')cart[id]=(cart[id]||0)+1;else if(button.dataset.cartAction==='minus'){if(cart[id]>1)cart[id]--;else delete cart[id];}else delete cart[id];saveCart();});
  var checkoutLink=$('#checkoutLink');if(checkoutLink)checkoutLink.addEventListener('click',function(event){if(!cartCount()){event.preventDefault();announce('Add a sample item before continuing to checkout.');}});

  function renderCheckout(){var host=$('#checkoutItems');if(!host)return;host.textContent='';products.filter(function(p){return cart[p.id];}).forEach(function(p){var row=document.createElement('p');row.className='checkout-item';var name=document.createElement('span');name.textContent=cart[p.id]+' × '+p.name;var price=document.createElement('strong');price.textContent=money(p.price*cart[p.id]);row.append(name,price);host.appendChild(row);});var total=subtotal(),shipping=shippingCost(total);$('#checkoutSubtotal').textContent=money(total);$('#checkoutShipping').textContent=shipping?money(shipping)+' · sample':(total?'Free':'—');$('#checkoutTotal').textContent=money(total+shipping);var form=$('#checkoutForm');if(form&&!total){form.querySelector('button[type="submit"]').disabled=true;$('#checkoutError').textContent='Your sample bag is empty. Add a product before checking out.';}}
  renderCartPage();renderCheckout();
  var checkoutForm=$('#checkoutForm');if(checkoutForm)checkoutForm.addEventListener('submit',function(event){event.preventDefault();var error=$('#checkoutError');error.textContent='';if(!cartCount()){error.textContent='Your sample bag is empty. Add a product before checking out.';return;}if(!checkoutForm.reportValidity())return;var name=$('#checkoutName').value.trim().split(/\s+/)[0];$('#confirmName').textContent=name;var summary=$('#confirmationSummary');summary.textContent='';products.filter(function(p){return cart[p.id];}).forEach(function(p){var line=document.createElement('p');line.textContent=cart[p.id]+' × '+p.name+' — '+money(p.price*cart[p.id]);summary.appendChild(line);});var total=subtotal(),ship=shippingCost(total),grand=total+ship;var amount=document.createElement('strong');amount.textContent='Sample total '+money(grand);summary.appendChild(amount);checkoutForm.hidden=true;$('#orderConfirmation').hidden=false;cart={};saveCart();$('#orderConfirmation').scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});});

  document.addEventListener('click',function(event){var button=event.target.closest('[data-add-product]');if(!button)return;var item=getProduct(button.dataset.addProduct);if(!item)return;cart[item.id]=(cart[item.id]||0)+1;saveCart();announce(item.name+' added to your sample bag.');});
  function renderShared(){ $$('[data-cart-count]').forEach(function(node){node.textContent=cartCount();});renderCartPage();renderCheckout();renderShop(); }
  // Mobile navigation.
  var toggle=$('.nav-toggle'),nav=$('#siteNav');if(toggle&&nav){toggle.addEventListener('click',function(){var open=toggle.getAttribute('aria-expanded')!=='true';toggle.setAttribute('aria-expanded',String(open));toggle.setAttribute('aria-label',open?'Close navigation':'Open navigation');nav.classList.toggle('is-open',open);});nav.addEventListener('click',function(e){if(e.target.closest('a')){toggle.setAttribute('aria-expanded','false');toggle.setAttribute('aria-label','Open navigation');nav.classList.remove('is-open');}});}
  $$('.ingredient-detail').forEach(function(detail){detail.addEventListener('toggle',function(){detail.classList.toggle('expanded',detail.open);});});
  renderShared();
})();
