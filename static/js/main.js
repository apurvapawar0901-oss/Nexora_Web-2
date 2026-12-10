/* NEXORA WEB — front-end behaviour (no libraries) */
(function () {
  'use strict';
  var doc = document, root = doc.documentElement;
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, c) { return (c || doc).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || doc).querySelectorAll(s)); };

  /* 1. Intro: gold N fills, shines, then fades (once per visit, home page only) */
  var boot = $('#boot');
  if (boot) {
    var finish = function () {
      boot.classList.add('done');
      try { sessionStorage.setItem('nx_boot', '1'); } catch (e) {}
      setTimeout(function () { boot.remove(); }, 700);
    };
    if (reduce || root.classList.contains('booted')) finish();
    else { setTimeout(finish, 1900); boot.addEventListener('click', finish); }
  }

  /* 1a. One-at-a-time hero headlines; shuffled without repeats across a full cycle */
  var hero = $('#hero');
  if (hero) {
    var headline = $('#heroTitle'), quotes = [];
    try { quotes = JSON.parse(hero.dataset.quotes || '[]'); } catch (e) {}
    quotes = quotes.filter(function(q, i){return typeof q==='string' && q.trim() && quotes.indexOf(q)===i;});
    if (headline && quotes.length > 1) {
      var quoteKey='nx_hero_quotes_v1', quoteState=null;
      function shuffleQuotes(){var ids=quotes.map(function(_,i){return i;});for(var i=ids.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1)),t=ids[i];ids[i]=ids[j];ids[j]=t;}return ids;}
      try { quoteState=JSON.parse(localStorage.getItem(quoteKey)||'null'); } catch(e) {}
      if (!quoteState || !Array.isArray(quoteState.remaining) || quoteState.remaining.some(function(i){return !Number.isInteger(i)||i<0||i>=quotes.length;}) || new Set(quoteState.remaining).size!==quoteState.remaining.length) quoteState={remaining:shuffleQuotes(),last:-1};
      function takeQuote(){
        if(!quoteState.remaining.length){quoteState.remaining=shuffleQuotes();if(quoteState.remaining[0]===quoteState.last){var swap=quoteState.remaining[0];quoteState.remaining[0]=quoteState.remaining[1];quoteState.remaining[1]=swap;}}
        var index=quoteState.remaining.shift();quoteState.last=index;
        try{localStorage.setItem(quoteKey,JSON.stringify(quoteState));}catch(e){}
        return quotes[index];
      }
      function revealQuote(text, animate){
        if(!animate){headline.textContent=text;requestAnimationFrame(function(){headline.classList.add('quote-active','quote-in');setTimeout(function(){headline.classList.remove('quote-in');},850);});return;}
        headline.classList.remove('quote-in');headline.classList.add('quote-out');
        window.setTimeout(function(){headline.textContent=text;headline.classList.remove('quote-out','quote-active');void headline.offsetWidth;headline.classList.add('quote-active','quote-in');window.setTimeout(function(){headline.classList.remove('quote-in');},850);},520);
      }
      revealQuote(takeQuote(),false);
      function rotateQuote(){if(document.visibilityState!=='hidden'&&!hero.contains(doc.activeElement))revealQuote(takeQuote(),true);window.setTimeout(rotateQuote,6200);}
      window.setTimeout(rotateQuote,reduce?9000:6200);
    }

    /* 1b. Hero vibe picker */
    var vibeButtons = $$('[data-vibe-choice]', hero), selectedVibe = 'bold';
    try { selectedVibe = localStorage.getItem('nx_hero_vibe') || 'bold'; } catch (e) {}
    function setVibe(value) {
      if (['bold','calm','luxury'].indexOf(value) < 0) value='bold';
      hero.dataset.vibe=value;
      vibeButtons.forEach(function(button){button.setAttribute('aria-pressed',String(button.dataset.vibeChoice===value));});
      try { localStorage.setItem('nx_hero_vibe',value); } catch (e) {}
    }
    vibeButtons.forEach(function(button){button.addEventListener('click',function(){setVibe(button.dataset.vibeChoice);});});
    setVibe(selectedVibe);
  }

  /* 2. Nav: glass background after scrolling, hide on scroll down, show on scroll up */
  var nav = $('#nav'), lastY = 0, toTop = $('#toTop');
  function onScroll() {
    var y = window.scrollY || 0;
    nav.classList.toggle('scrolled', y > 30);
    nav.classList.toggle('hide', y > 500 && y > lastY + 6);
    if (y < lastY - 6 || y < 500) nav.classList.remove('hide');
    lastY = y;
    var h = doc.documentElement.scrollHeight - window.innerHeight;
    if (nav) nav.style.setProperty('--scroll-p', h > 0 ? Math.min(1, Math.max(0, y / h)).toFixed(4) : '0');
    if (toTop) {
      toTop.classList.toggle('show', y > 600);
      toTop.style.setProperty('--p', (h > 0 ? Math.min(100, y / h * 100) : 0) + '%');
    }
    $$('[data-parallax]').forEach(function (el) {
      var r = el.parentElement.getBoundingClientRect();
      if (r.bottom < 0 || r.top > window.innerHeight) return;
      var p = (r.top + r.height / 2 - window.innerHeight / 2) / window.innerHeight;
      el.style.transform = 'translate3d(0,' + (p * -90).toFixed(1) + 'px,0) scale(1.04)';
    });
  }
  if (!reduce) { window.addEventListener('scroll', onScroll, { passive: true }); }
  else { window.addEventListener('scroll', function () { nav.classList.toggle('scrolled', window.scrollY > 30); }, { passive: true }); }
  onScroll();
  if (toTop) toTop.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: reduce ? 'auto' : 'smooth' }); });
  $$('[data-scroll]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var t = $(a.getAttribute('href')); if (!t) return;
      e.preventDefault(); t.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
    });
  });

  /* 3. Mobile menu */
  var sheet = $('#sheet'), burger = $('#burger');
  function sheetOpen(open) {
    sheet.classList.toggle('open', open);
    burger.setAttribute('aria-expanded', open);
    doc.body.style.overflow = open ? 'hidden' : '';
    if (open) $('#closeSheet').focus(); else burger.focus();
  }
  if (burger) {
    burger.addEventListener('click', function () { sheetOpen(true); });
    $('#closeSheet').addEventListener('click', function () { sheetOpen(false); });
    doc.addEventListener('keydown', function (e) { if (e.key === 'Escape' && sheet.classList.contains('open')) sheetOpen(false); });
    $$('a', sheet).forEach(function (a) { a.addEventListener('click', function () { sheetOpen(false); }); });
  }

  /* 4. Mouse parallax for blobs / floating N (desktop only) */
  var blobs = $$('.blob[data-depth], .foot-mark[data-depth]');
  if (blobs.length && !reduce && window.matchMedia('(hover:hover)').matches) {
    var tx = 0, ty = 0, cx = 0, cy = 0, raf = null;
    window.addEventListener('mousemove', function (e) {
      tx = e.clientX - window.innerWidth / 2; ty = e.clientY - window.innerHeight / 2;
      if (!raf) raf = requestAnimationFrame(tick);
    });
    var tick = function () {
      cx += (tx - cx) * 0.08; cy += (ty - cy) * 0.08;
      blobs.forEach(function (b) {
        var d = parseFloat(b.dataset.depth) || 0;
        b.style.transform = 'translate3d(' + (cx * d).toFixed(1) + 'px,' + (cy * d).toFixed(1) + 'px,0)';
      });
      raf = (Math.abs(tx - cx) + Math.abs(ty - cy) > 0.5) ? requestAnimationFrame(tick) : null;
    };
  }

  /* 5. 3D tilt + gold highlight on the logo card */
  $$('[data-tilt]').forEach(function (box) {
    var inner = $('.tilt-in', box);
    if (reduce) return;
    box.addEventListener('mousemove', function (e) {
      var r = box.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
      inner.style.setProperty('--ry', ((x - .5) * 16).toFixed(1) + 'deg');
      inner.style.setProperty('--rx', ((.5 - y) * 16).toFixed(1) + 'deg');
      inner.style.setProperty('--mx', (x * 100).toFixed(0) + '%');
      inner.style.setProperty('--my', (y * 100).toFixed(0) + '%');
    });
    box.addEventListener('mouseleave', function () {
      inner.style.setProperty('--rx', '0deg'); inner.style.setProperty('--ry', '0deg');
    });
  });

  /* 6. Work page: instant filtering without reload (links still work without JS) */
  var grid = $('#grid');
  if (grid) {
    $$('[data-filter]').forEach(function (chip) {
      chip.addEventListener('click', function (e) {
        e.preventDefault();
        var f = chip.dataset.filter;
        $$('[data-filter]').forEach(function (c) { c.removeAttribute('aria-current'); });
        chip.setAttribute('aria-current', 'true');
        $$('[data-cat]', grid).forEach(function (c) { c.hidden = !!f && c.dataset.cat !== f; });
        history.replaceState(null, '', chip.getAttribute('href'));
      });
    });
  }

  /* 7. Contact form: send in the background, show the animated N seal */
  var form = $('#contactForm');
  if (form && window.fetch) {
    var alertBox = $('#formAlert');
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      alertBox.className = ''; alertBox.textContent = '';
      if (!form.reportValidity()) return;
      form.classList.add('sending');
      fetch(form.action, {
        method: 'POST', body: new FormData(form),
        headers: { 'Accept': 'application/json', 'X-CSRF-Token': form._csrf.value }
      }).then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (res) {
          form.classList.remove('sending');
          if (!res.ok || !res.j.ok) { alertBox.className = 'alert error'; alertBox.textContent = res.j.message || 'Something went wrong.'; return; }
          var tpl = $('#sentTpl').content.cloneNode(true);
          $('[data-msg]', tpl).textContent = res.j.message;
          if (res.j.whatsapp) { var w = $('[data-wa]', tpl); w.href = res.j.whatsapp; w.hidden = false; }
          var box = $('#formbox'); box.innerHTML = ''; box.appendChild(tpl);
          box.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
        })
        .catch(function () {
          form.classList.remove('sending');
          alertBox.className = 'alert error'; alertBox.textContent = 'Could not reach the server. Please check your connection and try again.';
        });
    });
  }

  /* 8. Movable guided helper: local answers, English/Hindi/Marathi text and voice */
  var bot = $('#helperBot'), panel = $('#helperPanel'), closeHelper = $('#helperClose');
  if (bot && panel) {
    var chatLog = $('#chatLog'), chatForm = $('#chatForm'), chatInput = $('#chatInput');
    var languageSelect = $('#chatLanguage'), speakToggle = $('#speakReply');
    var readReplies = false, dragged = false, dragStart = null, savedPosition = null;
    var leadStep = '', leadData = {}, currentLang = 'en', conversationStarted = false;
    var copy = {
      en: {welcome:'Hi! I can help with a website, online store or learning platform. Type a question or pick a quick option.',quote:'Get a quote',question:'Ask a question',questionPrompt:'Sure. Type your question below and I’ll try to help.',namePrompt:'What name should I use?',nameError:'Please enter at least two characters for your name.',namePlaceholder:'Type your name…',inputPlaceholder:'Type your question…',servicePrompt:'What would you like to build?',services:['Business website','Online store','Learning platform','Something else'],budgetPrompt:'What budget range are you considering?',saving:'Saving your project basics…',saved:'Thanks, {name} — your project basics are with Nexora.',serverError:'I could not save that. Please pick a budget range again.',networkError:'I could not reach the server. Please try that budget choice again.',sending:'One moment while I save those details.',whatsapp:'Continue on WhatsApp',contact:'Continue to contact form',languageChanged:'Language updated. How can I help?',voiceHint:'For Hindi or Marathi voice input, choose that language above before speaking.',listening:'Listening…',voiceError:'Could not hear that. Please try again or type your question.',voiceUnsupported:'Voice input depends on browser support.',
        hello:'Hi! I can help you choose a service or explain how to get started. What are you planning to build?',price:'Pricing depends on the pages and features you need. Share a few details through the project form and Nexora can prepare a suitable quote.',store:'An online store can include product pages, a cart, payment setup and order management. Tell us what you plan to sell and we can discuss the right setup.',education:'A learning site can include course pages, student accounts, lessons and progress tracking. The exact features depend on how you teach.',website:'Nexora offers website design and development, from a simple business site to a custom web app. Think about the main action you want visitors to take.',process:'Start by sharing your goal, needed features and approximate timing. Use the Start a project button to send the details; Nexora will follow up.',time:'Timing depends on the scope and how quickly content and feedback are ready. Send the project details and Nexora can suggest a timeline.',contact:'Use the Start a project button in the menu or the contact page to reach Nexora directly.',fallback:'I can help with websites, online stores, learning platforms, timelines and getting a quote. Try one of those topics, or use Start a project to ask Nexora directly.'},
      hi: {welcome:'नमस्ते! मैं वेबसाइट, ऑनलाइन स्टोर या लर्निंग प्लेटफ़ॉर्म के बारे में मदद कर सकता हूँ। सवाल लिखें या नीचे विकल्प चुनें।',quote:'कोटेशन पूछें',question:'सवाल पूछें',questionPrompt:'ज़रूर। अपना सवाल लिखें, मैं मदद करने की कोशिश करूँगा।',namePrompt:'मैं आपको किस नाम से बुलाऊँ?',nameError:'कृपया नाम कम से कम दो अक्षरों में लिखें।',namePlaceholder:'अपना नाम लिखें…',inputPlaceholder:'अपना सवाल लिखें…',servicePrompt:'आप क्या बनवाना चाहते हैं?',services:['बिज़नेस वेबसाइट','ऑनलाइन स्टोर','लर्निंग प्लेटफ़ॉर्म','कुछ और'],budgetPrompt:'आपका अनुमानित बजट कितना है?',saving:'आपके प्रोजेक्ट की जानकारी सेव हो रही है…',saved:'धन्यवाद {name} — आपकी प्रोजेक्ट जानकारी Nexora को मिल गई है।',serverError:'जानकारी सेव नहीं हो पाई। कृपया बजट फिर से चुनें।',networkError:'सर्वर से संपर्क नहीं हो पाया। कृपया बजट फिर से चुनें।',sending:'एक पल, आपकी जानकारी सेव हो रही है।',whatsapp:'WhatsApp पर जारी रखें',contact:'संपर्क फ़ॉर्म खोलें',languageChanged:'भाषा बदल गई है। मैं आपकी क्या मदद करूँ?',voiceHint:'हिन्दी में बोलने के लिए ऊपर भाषा में हिन्दी चुनें।',listening:'सुन रहा हूँ…',voiceError:'आवाज़ समझ नहीं आई। फिर से बोलें या सवाल लिखें।',voiceUnsupported:'वॉइस इनपुट इस ब्राउज़र में उपलब्ध नहीं है।',
        hello:'नमस्ते! मैं वेबसाइट, ऑनलाइन स्टोर या लर्निंग प्लेटफ़ॉर्म चुनने और शुरुआत समझने में मदद कर सकता हूँ। आप क्या बनाना चाहते हैं?',price:'कीमत आपके पेज और ज़रूरी सुविधाओं पर निर्भर करती है। प्रोजेक्ट फ़ॉर्म में कुछ जानकारी भेजें, Nexora आपके लिए उपयुक्त अनुमान दे सकता है।',store:'ऑनलाइन स्टोर में प्रोडक्ट पेज, कार्ट, पेमेंट और ऑर्डर मैनेजमेंट हो सकता है। आप क्या बेचना चाहते हैं, बताइए ताकि सही सेटअप पर बात कर सकें।',education:'लर्निंग वेबसाइट में कोर्स पेज, छात्र खाते, पाठ और प्रगति ट्रैकिंग हो सकती है। ज़रूरी सुविधाएँ आपके पढ़ाने के तरीके पर निर्भर करेंगी।',website:'Nexora साधारण बिज़नेस वेबसाइट से लेकर कस्टम वेब ऐप तक डिज़ाइन और डेवलप करता है। सोचें कि आप वेबसाइट पर आने वाले लोगों से क्या करवाना चाहते हैं।',process:'पहले अपना लक्ष्य, ज़रूरी सुविधाएँ और अनुमानित समय बताइए। Start a project बटन से जानकारी भेजें, Nexora आपसे संपर्क करेगा।',time:'समय प्रोजेक्ट के दायरे और कंटेंट व फ़ीडबैक मिलने की गति पर निर्भर करता है। जानकारी भेजें, Nexora अनुमानित समय बता सकता है।',contact:'Nexora से संपर्क करने के लिए मेनू का Start a project बटन या Contact पेज खोलें।',fallback:'मैं वेबसाइट, ऑनलाइन स्टोर, लर्निंग प्लेटफ़ॉर्म, समय और कोटेशन में मदद कर सकता हूँ। इनमें से कुछ पूछें या Start a project बटन से Nexora को लिखें।'},
      mr: {welcome:'नमस्कार! वेबसाइट, ऑनलाइन दुकान किंवा शिक्षण प्लॅटफॉर्मबद्दल मी मदत करू शकतो. प्रश्न लिहा किंवा खालील पर्याय निवडा.',quote:'अंदाजित खर्च विचारा',question:'प्रश्न विचारा',questionPrompt:'नक्की. तुमचा प्रश्न लिहा, मी मदत करण्याचा प्रयत्न करतो.',namePrompt:'तुमचे नाव काय लिहू?',nameError:'कृपया किमान दोन अक्षरांचे नाव लिहा.',namePlaceholder:'तुमचे नाव लिहा…',inputPlaceholder:'तुमचा प्रश्न लिहा…',servicePrompt:'तुम्हाला काय बनवायचे आहे?',services:['व्यवसायाची वेबसाइट','ऑनलाइन दुकान','शिक्षण प्लॅटफॉर्म','काहीतरी वेगळे'],budgetPrompt:'तुमचे अंदाजित बजेट किती आहे?',saving:'तुमच्या प्रोजेक्टची माहिती जतन होत आहे…',saved:'धन्यवाद {name} — तुमच्या प्रोजेक्टची माहिती Nexora कडे पोहोचली.',serverError:'माहिती जतन झाली नाही. कृपया बजेट पुन्हा निवडा.',networkError:'सर्व्हरशी संपर्क झाला नाही. कृपया बजेट पुन्हा निवडा.',sending:'एक क्षण, माहिती जतन करत आहे.',whatsapp:'WhatsApp वर पुढे जा',contact:'संपर्क फॉर्म उघडा',languageChanged:'भाषा बदलली आहे. मी कशी मदत करू?',voiceHint:'मराठीत बोलण्यासाठी वरच्या भाषा यादीत मराठी निवडा.',listening:'ऐकत आहे…',voiceError:'आवाज समजला नाही. पुन्हा बोला किंवा प्रश्न टाइप करा.',voiceUnsupported:'या ब्राउझरमध्ये व्हॉइस इनपुट उपलब्ध नाही.',
        hello:'नमस्कार! वेबसाइट, ऑनलाइन दुकान किंवा शिक्षण प्लॅटफॉर्म निवडण्यात आणि सुरुवात करण्यात मी मदत करू शकतो. तुम्हाला काय बनवायचे आहे?',price:'किंमत पेज आणि आवश्यक सुविधांवर अवलंबून असते. प्रोजेक्ट फॉर्ममधून माहिती पाठवा; Nexora योग्य अंदाज देऊ शकते.',store:'ऑनलाइन दुकानात उत्पादनांची पेजेस, कार्ट, पेमेंट आणि ऑर्डर व्यवस्थापन असू शकते. तुम्ही काय विकणार आहात ते सांगा, म्हणजे योग्य पर्याय ठरवता येईल.',education:'शिक्षण वेबसाइटमध्ये कोर्स पेजेस, विद्यार्थी खाती, धडे आणि प्रगतीचा मागोवा असू शकतो. योग्य सुविधा तुमच्या शिकवण्याच्या पद्धतीवर ठरतील.',website:'Nexora साध्या व्यवसाय वेबसाइटपासून कस्टम वेब ॲपपर्यंत डिझाइन आणि डेव्हलप करते. वेबसाइटवर आलेल्या लोकांनी कोणती कृती करावी हे ठरवा.',process:'तुमचे उद्दिष्ट, आवश्यक सुविधा आणि अंदाजे वेळ सांगा. Start a project बटणातून माहिती पाठवा; Nexora तुमच्याशी संपर्क करेल.',time:'वेळ कामाच्या व्याप्तीवर आणि मजकूर व अभिप्राय किती लवकर मिळतात यावर अवलंबून असतो. माहिती पाठवा, Nexora अंदाजे वेळ सांगू शकते.',contact:'Nexora शी संपर्क साधण्यासाठी मेनूमधील Start a project बटण किंवा Contact पेज वापरा.',fallback:'वेबसाइट, ऑनलाइन दुकान, शिक्षण प्लॅटफॉर्म, वेळ आणि अंदाजित खर्चाबद्दल मी मदत करू शकतो. यापैकी प्रश्न विचारा किंवा Start a project मधून Nexora ला लिहा.'}
    };
    function detectLanguage(text) {
      var selected=languageSelect?languageSelect.value:'auto', q=(text||'').toLowerCase();
      if(selected==='hi'||selected==='mr'||selected==='en')return selected;
      if(/(मला|माझा|माझी|माझे|आहे|आहेत|पाहिजे|व्यवसाय|शिक्षण|किती|कसे|करायचे|मराठी)|\b(mala|majha|majhi|maza|ahe|aahe|pahije|vyavsay|shikshan|kiti|kasa|kashi|marathi)\b/.test(q))return 'mr';
      if(/[\u0900-\u097F]/.test(q)||/\b(namaste|mujhe|chahiye|kitna|kitni|kaise|kya|hindi|dukaan|banwana|banao|shuru|sampark)\b/.test(q))return 'hi';
      return currentLang||'en';
    }
    function localeFor(lang) { return lang==='hi'?'hi-IN':lang==='mr'?'mr-IN':'en-IN'; }
    function tr(key) { return copy[currentLang][key]; }
    function updateWelcome() {
      if(conversationStarted)return;
      var welcome=$('#chatWelcome'), choices=$('#chatWelcomeChoices');
      if(welcome){welcome.textContent=tr('welcome');welcome.lang=localeFor(currentLang);}
      if(choices)choices.querySelectorAll('button').forEach(function(b){b.textContent=tr(b.dataset.chatAction==='lead'?'quote':'question');});
    }
    function updateLanguage() {
      if(languageSelect&&languageSelect.value!=='auto')currentLang=languageSelect.value;
      else currentLang='en';
      updateWelcome();
      chatInput.placeholder=tr('inputPlaceholder');
      chatInput.lang=localeFor(currentLang);
      var note=$('#voiceNote');if(note)note.textContent=tr('voiceHint');
      if(typeof recognition!=='undefined')recognition.lang=localeFor(currentLang);
    }
    try { savedPosition = JSON.parse(localStorage.getItem('nx_helper_position') || 'null'); } catch (e) {}
    function placeBot(x, y) {
      var maxX = Math.max(8, window.innerWidth - bot.offsetWidth - 8), maxY = Math.max(8, window.innerHeight - bot.offsetHeight - 8);
      x = Math.max(8, Math.min(maxX, x)); y = Math.max(8, Math.min(maxY, y));
      var helper = $('#nexoraHelper'); helper.style.left = x + 'px'; helper.style.top = y + 'px'; helper.style.right = 'auto'; helper.style.bottom = 'auto';
      var panelWidth=Math.min(370,window.innerWidth-28), alignLeft=x+panelWidth<=window.innerWidth-8;
      panel.style.left = alignLeft ? '0' : 'auto'; panel.style.right = alignLeft ? 'auto' : '0';
      panel.style.top = y < window.innerHeight * .52 ? '76px' : 'auto'; panel.style.bottom = y < window.innerHeight * .52 ? 'auto' : '76px';
      try { localStorage.setItem('nx_helper_position', JSON.stringify({x:x,y:y})); } catch (e) {}
    }
    if (savedPosition && typeof savedPosition.x === 'number') placeBot(savedPosition.x, savedPosition.y);
    bot.addEventListener('pointerdown', function (e) { dragged = false; dragStart = {x:e.clientX,y:e.clientY,left:bot.getBoundingClientRect().left,top:bot.getBoundingClientRect().top}; bot.setPointerCapture(e.pointerId); });
    bot.addEventListener('pointermove', function (e) {
      if (!dragStart) return;
      var dx=e.clientX-dragStart.x, dy=e.clientY-dragStart.y;
      if (!dragged && Math.hypot(dx,dy)>7) dragged=true;
      if (dragged) placeBot(dragStart.left+dx,dragStart.top+dy);
    });
    bot.addEventListener('pointerup', function () { dragStart=null; });
    bot.addEventListener('pointercancel', function () { dragStart=null; });
    bot.addEventListener('keydown', function (e) {
      var step=e.shiftKey?30:12, x=bot.getBoundingClientRect().left, y=bot.getBoundingClientRect().top;
      if(e.key==='ArrowLeft'||e.key==='ArrowRight'||e.key==='ArrowUp'||e.key==='ArrowDown') { e.preventDefault(); placeBot(x+(e.key==='ArrowLeft'?-step:e.key==='ArrowRight'?step:0),y+(e.key==='ArrowUp'?-step:e.key==='ArrowDown'?step:0)); }
    });
    window.addEventListener('resize', function () { if (bot.style.left) placeBot(parseFloat(bot.style.left),parseFloat(bot.style.top)); });
    bot.addEventListener('click', function () { if (dragged) { dragged=false; return; } panel.hidden=!panel.hidden; bot.setAttribute('aria-expanded',String(!panel.hidden)); if (!panel.hidden) chatInput.focus(); });
    closeHelper.addEventListener('click', function () { panel.hidden=true; bot.setAttribute('aria-expanded','false'); });
    doc.addEventListener('keydown', function(e){if(e.key==='Escape'&&!panel.hidden){panel.hidden=true;bot.setAttribute('aria-expanded','false');bot.focus();}});
    if(languageSelect)languageSelect.addEventListener('change',function(){updateLanguage();if(conversationStarted)addBubble(tr('languageChanged'),'bot');});

    var chatHistory = [], historyKey = 'nx_chat_history_v1', isThinking = false;
    var chatSend = $('#chatSend'), chatReset = $('#chatReset'), helperEl = $('#nexoraHelper');
    var chatUrl = helperEl ? helperEl.dataset.chatUrl : '', chatCsrf = helperEl ? helperEl.dataset.csrf : '';
    var defaultWelcome = helperEl ? (helperEl.dataset.welcome || tr('welcome')) : tr('welcome');
    var suggestions = [];
    try { suggestions = JSON.parse((helperEl && helperEl.dataset.suggestions) || '[]'); } catch (e) {}

    function saveHistory() {
      try { sessionStorage.setItem(historyKey, JSON.stringify(chatHistory.slice(-16))); } catch (e) {}
    }
    function addBubble(text, who, extraClass) {
      var p=doc.createElement('p');
      p.className='chat-bubble '+(who==='user'?'user-reply':'bot-reply')+(extraClass?' '+extraClass:'');
      p.lang=localeFor(currentLang); p.textContent=text;
      chatLog.appendChild(p); chatLog.scrollTop=chatLog.scrollHeight;
      if (who!=='user' && !extraClass && readReplies && window.speechSynthesis) { window.speechSynthesis.cancel(); var utterance=new SpeechSynthesisUtterance(text);utterance.lang=localeFor(currentLang);window.speechSynthesis.speak(utterance); }
      return p;
    }
    function showTyping() {
      var p=doc.createElement('p'); p.className='chat-bubble bot-reply chat-typing';
      p.setAttribute('aria-label','Typing'); p.innerHTML='<i></i><i></i><i></i>';
      chatLog.appendChild(p); chatLog.scrollTop=chatLog.scrollHeight;
      return p;
    }
    function setBusy(busy) {
      isThinking = busy;
      if (chatInput) chatInput.disabled = busy;
      if (chatSend) chatSend.disabled = busy;
    }
    function showChoices(options) {
      var group=doc.createElement('div'); group.className='chat-choices';
      options.forEach(function(option){var b=doc.createElement('button');b.type='button';b.textContent=option.label;b.dataset.chatAction=option.action||'pick';if(option.value)b.dataset.value=option.value;group.appendChild(b);});
      chatLog.appendChild(group);chatLog.scrollTop=chatLog.scrollHeight;
    }
    function renderWelcome() {
      chatLog.innerHTML='';
      var w=doc.createElement('p'); w.className='chat-bubble bot-reply'; w.id='chatWelcome'; w.textContent=defaultWelcome;
      chatLog.appendChild(w);
      var opts=[{label:tr('quote'),action:'lead'}];
      suggestions.forEach(function(sq){opts.push({label:sq,action:'ask',value:sq});});
      var g=doc.createElement('div'); g.className='chat-choices'; g.id='chatWelcomeChoices';
      opts.forEach(function(option){var b=doc.createElement('button');b.type='button';b.textContent=option.label;b.dataset.chatAction=option.action;if(option.value)b.dataset.value=option.value;g.appendChild(b);});
      chatLog.appendChild(g);
    }
    function askAI(text) {
      if (!chatUrl || isThinking) return;
      setBusy(true);
      var typingEl = showTyping();
      var langParam = languageSelect ? languageSelect.value : 'auto';
      fetch(chatUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json', 'X-CSRF-Token': chatCsrf },
        body: JSON.stringify({ message: text, history: chatHistory, language: langParam })
      })
        .then(function (r) { return r.json().then(function (j) { return { ok: r.ok, j: j }; }); })
        .then(function (res) {
          typingEl.remove(); setBusy(false);
          if (!res.ok || !res.j.ok) {
            addBubble((res.j && res.j.message) || 'Sorry, I could not reply right now.', 'bot', 'bot-error');
            return;
          }
          chatHistory.push({ role: 'user', text: text });
          chatHistory.push({ role: 'assistant', text: res.j.reply });
          saveHistory();
          addBubble(res.j.reply, 'bot');
        })
        .catch(function () {
          typingEl.remove(); setBusy(false);
          addBubble('Network error — please check your connection and try again.', 'bot', 'bot-error');
        })
        .finally(function () { if (chatInput) chatInput.focus(); });
    }
    function askForService() {
      leadStep='service'; addBubble(tr('servicePrompt'),'bot');
      showChoices(copy[currentLang].services.map(function(label,i){return {label:label,value:['Business website','Online store','Learning platform','Something else'][i]};}));
    }
    function sendLead() {
      var helper=$('#nexoraHelper'), budgets=[];
      try{budgets=JSON.parse(helper.dataset.budgets||'[]');}catch(e){}
      leadStep='budget'; addBubble(tr('budgetPrompt'),'bot');
      showChoices(budgets.map(function(value){return {label:value,value:value};}));
    }
    function saveLead(budget) {
      leadData.budget=budget;leadStep='sending';addBubble(budget,'user');addBubble(tr('saving'),'bot');
      fetch($('#nexoraHelper').dataset.leadUrl,{method:'POST',headers:{'Content-Type':'application/json','Accept':'application/json','X-CSRF-Token':chatCsrf},body:JSON.stringify(Object.assign({},leadData,{language:currentLang}))})
        .then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j};});})
        .then(function(res){if(!res.ok||!res.j.ok){leadStep='budget';addBubble(tr('serverError'),'bot');sendLead();return;}
          leadStep='';addBubble(tr('saved').replace('{name}',leadData.name.split(/\s+/)[0]),'bot');var a=doc.createElement('a');a.className='chat-handoff';a.href=res.j.whatsapp||res.j.contact;if(res.j.whatsapp){a.target='_blank';a.rel='noopener';a.textContent=tr('whatsapp');}else{a.textContent=tr('contact');}chatLog.appendChild(a);chatLog.scrollTop=chatLog.scrollHeight;
        }).catch(function(){leadStep='budget';addBubble(tr('networkError'),'bot');sendLead();});
    }
    chatLog.addEventListener('click',function(e){
      var button=e.target.closest('[data-chat-action]');if(!button||isThinking)return;
      var action=button.dataset.chatAction,value=button.dataset.value,label=button.textContent;
      var group=button.closest('.chat-choices');if(group)group.remove();
      if(action==='lead'){conversationStarted=true;leadStep='name';leadData={};addBubble(tr('namePrompt'),'bot');chatInput.placeholder=tr('namePlaceholder');chatInput.focus();}
      else if(action==='question'){conversationStarted=true;leadStep='';addBubble(tr('questionPrompt'),'bot');chatInput.placeholder=tr('inputPlaceholder');chatInput.focus();}
      else if(action==='ask'){conversationStarted=true;leadStep='';addBubble(value||label,'user');askAI(value||label);}
      else if(leadStep==='service'){leadData.service=value;addBubble(label,'user');sendLead();}
      else if(leadStep==='budget'){saveLead(value);}
    });
    if (chatReset) {
      chatReset.addEventListener('click', function () {
        if (isThinking) return;
        chatHistory = []; leadStep = ''; leadData = {}; conversationStarted = false;
        try { sessionStorage.removeItem(historyKey); } catch (e) {}
        renderWelcome();
        chatInput.placeholder = tr('inputPlaceholder');
        chatInput.focus();
      });
    }
    try {
      var savedHist = JSON.parse(sessionStorage.getItem(historyKey) || '[]');
      if (Array.isArray(savedHist) && savedHist.length) {
        chatHistory = savedHist;
        conversationStarted = true;
        var wc = $('#chatWelcomeChoices'); if (wc) wc.remove();
        savedHist.forEach(function (m) { addBubble(m.text, m.role === 'user' ? 'user' : 'bot'); });
      }
    } catch (e) {}
    updateLanguage();
    chatForm.addEventListener('submit', function (e) { e.preventDefault(); if(isThinking)return; var text=chatInput.value.trim(); if(!text)return; if(leadStep!=='name')currentLang=detectLanguage(text);updateWelcome(); chatInput.placeholder=tr('inputPlaceholder');chatInput.lang=localeFor(currentLang);if(voiceNote)voiceNote.textContent=tr('voiceHint'); conversationStarted=true; addBubble(text,'user'); chatInput.value='';
      if(leadStep==='name'){if(text.length<2){addBubble(tr('nameError'),'bot');return;}leadData.name=text.slice(0,80);chatInput.placeholder=tr('inputPlaceholder');askForService();return;}
      if(leadStep==='sending'){addBubble(tr('sending'),'bot');return;}
      var wc = $('#chatWelcomeChoices'); if (wc) wc.remove();
      askAI(text);
    });
    speakToggle.addEventListener('click', function () { readReplies=!readReplies; speakToggle.setAttribute('aria-pressed',String(readReplies)); speakToggle.textContent=readReplies?'🔊 Replies spoken':'🔊 Read replies'; if(!readReplies&&window.speechSynthesis)window.speechSynthesis.cancel(); });
    var SpeechRecognition=window.SpeechRecognition||window.webkitSpeechRecognition, voiceButton=$('#voiceInput'), voiceNote=$('#voiceNote');
    if (!SpeechRecognition) { if(voiceButton)voiceButton.title='Voice input is not supported by this browser'; if(voiceNote)voiceNote.textContent=tr('voiceUnsupported')+' '+tr('voiceHint'); }
    else {
      var recognition=new SpeechRecognition(); recognition.lang=localeFor(currentLang); recognition.interimResults=false;
      recognition.onstart=function(){if(voiceNote)voiceNote.textContent=tr('listening');if(voiceButton)voiceButton.setAttribute('aria-pressed','true');};
      recognition.onend=function(){if(voiceButton)voiceButton.setAttribute('aria-pressed','false');if(voiceNote&&voiceNote.textContent===tr('listening'))voiceNote.textContent=tr('voiceHint');};
      recognition.onerror=function(){if(voiceNote)voiceNote.textContent=tr('voiceError');};
      recognition.onresult=function(e){chatInput.value=e.results[0][0].transcript;chatForm.requestSubmit();};
      if(voiceButton)voiceButton.addEventListener('click',function(){recognition.lang=localeFor(!languageSelect||languageSelect.value==='auto'?currentLang:languageSelect.value);try{recognition.start();}catch(e){if(voiceNote)voiceNote.textContent=tr('listening');}});
    }
  }

  /* 9. Keyboard and touch support for team flip cards */
  $$('.crew-card--flip').forEach(function(card){
    card.addEventListener('click',function(){
      if(window.matchMedia('(hover: none)').matches)card.classList.toggle('is-flipped');
    });
    card.addEventListener('keydown',function(e){
      if(e.key==='Enter'||e.key===' '){e.preventDefault();card.classList.toggle('is-flipped');}
    });
  });

  var feedbackForm=$('#feedbackForm');
  if (feedbackForm && window.fetch) feedbackForm.addEventListener('submit',function(e){
    e.preventDefault(); if(!feedbackForm.reportValidity())return;
    var feedbackStatus=$('#feedbackStatus'); feedbackStatus.textContent='Sending…';
    fetch(feedbackForm.action,{method:'POST',body:new FormData(feedbackForm),headers:{'Accept':'application/json','X-CSRF-Token':feedbackForm._csrf.value}})
      .then(function(r){return r.json().then(function(j){return {ok:r.ok,j:j};});})
      .then(function(res){feedbackStatus.textContent=res.j.message||'Thanks for your feedback.';if(res.ok&&res.j.ok)feedbackForm.reset();})
      .catch(function(){feedbackStatus.textContent='Could not send feedback. Please try again.';});
  });

  /* 11. Scroll reveal for pricing, team & FAQ */
  var reveals = $$('[data-reveal]');
  if (reveals.length) {
    if (reduce || !('IntersectionObserver' in window)) {
      reveals.forEach(function (el) { el.classList.add('is-in'); });
    } else {
      var obs = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-in');
            obs.unobserve(entry.target);
          }
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
      reveals.forEach(function (el) { obs.observe(el); });
    }
  }

  /* 12. Pricing spotlight glow + package filter */
  $$('[data-spotlight]').forEach(function (card) {
    if (reduce) return;
    card.addEventListener('mousemove', function (e) {
      var r = card.getBoundingClientRect();
      card.style.setProperty('--mx', (((e.clientX - r.left) / r.width) * 100).toFixed(1) + '%');
      card.style.setProperty('--my', (((e.clientY - r.top) / r.height) * 100).toFixed(1) + '%');
    });
  });
  var planFilters = $$('[data-plan-filter]');
  if (planFilters.length) {
    var planCards = $$('#pricingGrid .pricing-card');
    planFilters.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var mode = btn.dataset.planFilter;
        planFilters.forEach(function (b) {
          var active = b === btn;
          b.classList.toggle('is-active', active);
          b.setAttribute('aria-pressed', String(active));
        });
        planCards.forEach(function (c) {
          c.hidden = (mode === 'popular' && c.dataset.popular !== '1');
        });
      });
    });
  }

  /* 13. Team orbit nodes -> highlight & jump to crew card */
  var crewNodes = $$('[data-crew-node]');
  if (crewNodes.length) {
    var crewCards = $$('[data-member-idx]');
    crewNodes.forEach(function (node) {
      var idx = node.dataset.crewNode;
      var card = crewCards.find(function (c) { return c.dataset.memberIdx === idx; });
      if (!card) return;
      node.addEventListener('mouseenter', function () {
        node.classList.add('is-active');
        card.classList.add('is-highlighted');
      });
      node.addEventListener('mouseleave', function () {
        node.classList.remove('is-active');
        card.classList.remove('is-highlighted');
      });
      node.addEventListener('click', function () {
        card.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
        card.classList.add('is-highlighted', 'is-flipped');
        setTimeout(function () { card.classList.remove('is-highlighted'); }, 1800);
      });
    });
  }

  /* 13b. Flip all team cards wave toggle */
  var flipAll = $('#flipAllTeam');
  if (flipAll) {
    var allCrew = $$('.crew-card--flip');
    flipAll.addEventListener('click', function () {
      var next = flipAll.getAttribute('aria-pressed') !== 'true';
      flipAll.setAttribute('aria-pressed', String(next));
      flipAll.textContent = next ? 'Show front ↺' : 'Flip all cards ↻';
      allCrew.forEach(function (c, i) {
        setTimeout(function () { c.classList.toggle('is-flipped', next); }, reduce ? 0 : i * 90);
      });
    });
  }

  /* 13c. 3D perspective tilt on pricing & team cards */
  if (!reduce && window.matchMedia('(hover:hover)').matches) {
    $$('[data-tilt-card]').forEach(function (card) {
      card.addEventListener('mousemove', function (e) {
        var r = card.getBoundingClientRect();
        var rx = (((e.clientY - r.top) / r.height) - 0.5) * -7;
        var ry = (((e.clientX - r.left) / r.width) - 0.5) * 7;
        card.style.transform = 'perspective(900px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg) translateY(-6px)';
      });
      card.addEventListener('mouseleave', function () {
        card.style.transform = '';
      });
    });
  }

  /* 13d. Interactive Pricing Showcase Estimator */
  var est = $('#priceEstimator');
  if (est) {
    var tierBtns = $$('[data-est-tier]', est), pageRange = $('#estPages'), pageVal = $('#estPagesVal');
    var addonBoxes = $$('[data-addon-name]', est), curBtns = $$('[data-est-cur]', est);
    var estTotal = $('#estTotal'), estSummary = $('#estSummary'), estQuoteBtn = $('#estQuoteBtn');
    var basePrice = 12000, tierName = 'Starter Website', cur = 'INR';
    function updateEst() {
      var pages = parseInt(pageRange.value, 10) || 5;
      if (pageVal) pageVal.textContent = pages + (pages === 1 ? ' page' : ' pages');
      var extraPages = Math.max(0, pages - 5) * 1500;
      var addonSum = 0, addonNames = [];
      addonBoxes.forEach(function (cb) {
        if (cb.checked) { addonSum += parseInt(cb.value, 10) || 0; addonNames.push(cb.dataset.addonName); }
      });
      var inr = basePrice + extraPages + addonSum;
      var formatted = cur === 'USD'
        ? '$' + Math.round(inr / 84).toLocaleString('en-US')
        : '₹' + inr.toLocaleString('en-IN');
      if (estTotal) {
        estTotal.textContent = formatted;
        estTotal.classList.remove('is-bump');
        void estTotal.offsetWidth;
        estTotal.classList.add('is-bump');
      }
      var summary = tierName + ' · ' + pages + ' pages' + (addonNames.length ? ' + ' + addonNames.join(', ') : '');
      if (estSummary) estSummary.textContent = summary;
      if (estQuoteBtn) {
        var baseHref = estQuoteBtn.getAttribute('href').split('?')[0];
        estQuoteBtn.setAttribute('href', baseHref + '?service=' + encodeURIComponent(tierName + ' (' + formatted + ')'));
      }
    }
    tierBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        tierBtns.forEach(function (x) { x.classList.toggle('is-active', x === b); });
        basePrice = parseInt(b.dataset.estTier, 10) || 12000;
        tierName = b.dataset.estName || 'Starter Website';
        updateEst();
      });
    });
    curBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        curBtns.forEach(function (x) { x.classList.toggle('is-active', x === b); });
        cur = b.dataset.estCur || 'INR';
        updateEst();
      });
    });
    if (pageRange) pageRange.addEventListener('input', updateEst);
    addonBoxes.forEach(function (cb) { cb.addEventListener('change', updateEst); });
    updateEst();
  }

  /* 14. FAQ live search + topic filter */
  var faqSearch = $('#faqSearch'), faqTopics = $$('[data-faq-topic]');
  if (faqSearch || faqTopics.length) {
    var faqItems = $$('#faqContainer .faq-item'), faqCount = $('#faqCount'), faqEmpty = $('#faqEmpty');
    var activeTopic = '';
    function filterFaqs() {
      var q = faqSearch ? faqSearch.value.trim().toLowerCase() : '';
      var terms = activeTopic ? activeTopic.split(/\s+/) : [];
      var shown = 0;
      faqItems.forEach(function (item) {
        var txt = item.textContent.toLowerCase();
        var matchSearch = !q || txt.indexOf(q) !== -1;
        var matchTopic = !terms.length || terms.some(function (t) { return txt.indexOf(t) !== -1; });
        var match = matchSearch && matchTopic;
        item.hidden = !match;
        if (match) {
          shown++;
          if (q || terms.length) item.open = true;
        }
      });
      if (faqCount) faqCount.textContent = shown + ' question' + (shown === 1 ? '' : 's');
      if (faqEmpty) faqEmpty.hidden = shown > 0;
    }
    if (faqSearch) faqSearch.addEventListener('input', filterFaqs);
    faqTopics.forEach(function (btn) {
      btn.addEventListener('click', function () {
        faqTopics.forEach(function (b) { b.classList.toggle('is-active', b === btn); });
        activeTopic = btn.dataset.faqTopic || '';
        filterFaqs();
      });
    });
  }
})();
