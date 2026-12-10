(function () {
  'use strict';
  var $ = function (selector, scope) { return (scope || document).querySelector(selector); };
  var $$ = function (selector, scope) { return Array.prototype.slice.call((scope || document).querySelectorAll(selector)); };

  // Small-screen navigation.
  var navToggle = $('.nav-toggle'), nav = $('#mainNav');
  if (navToggle && nav) {
    navToggle.addEventListener('click', function () {
      var expanded = navToggle.getAttribute('aria-expanded') !== 'true';
      navToggle.setAttribute('aria-expanded', String(expanded));
      navToggle.setAttribute('aria-label', expanded ? 'Close navigation' : 'Open navigation');
      nav.classList.toggle('is-open', expanded);
    });
    nav.addEventListener('click', function (event) {
      if (!event.target.closest('a')) return;
      navToggle.setAttribute('aria-expanded', 'false');
      navToggle.setAttribute('aria-label', 'Open navigation');
      nav.classList.remove('is-open');
    });
  }

  // Accessible before/after illustration slider.
  var comparisonRange = $('#comparisonRange'), beforePanel = $('#beforePanel'), comparisonHandle = $('#comparisonHandle');
  function updateComparison() {
    if (!comparisonRange || !beforePanel || !comparisonHandle) return;
    var value = Number(comparisonRange.value);
    beforePanel.style.clipPath = 'inset(0 ' + (100 - value) + '% 0 0)';
    comparisonHandle.style.left = value + '%';
  }
  if (comparisonRange) { comparisonRange.addEventListener('input', updateComparison); updateComparison(); }

  // General information helper: it doesn't diagnose or provide personal treatment advice.
  var helperQuestion = $('#helperQuestion'), helperOptions = $('#helperOptions'), helperStepLabel = $('#helperStepLabel'), helperProgress = $('#helperProgress'), helperResult = $('#helperResult');
  var questions = [
    {title:'What brings you here today?', options:[['routine','A routine check-up'],['concern','A tooth or gum concern'],['smile','I have a question about my smile'],['family','A visit for my child or family']]},
    {title:'How long have you had this question?', options:[['new','It is new'],['ongoing','It has been around a while'],['unsure','I am not sure'],['routine','No concern — planning ahead']]},
    {title:'What would feel helpful at a visit?', options:[['talk','A conversation and an assessment'],['options','Learning about possible options'],['routine','A routine visit'],['family','A family-friendly introduction']]},
    {title:'What would you like to do next?', options:[['book','Request a visit'],['learn','Read general information first'],['ask','Ask a dental professional'],['urgent','This feels urgent']]}
  ];
  var answers = [], currentQuestion = 0;
  function renderHelper() {
    if (!helperQuestion || !helperOptions) return;
    var current = questions[currentQuestion];
    helperQuestion.textContent = current.title;
    helperStepLabel.textContent = 'QUESTION ' + (currentQuestion + 1) + ' OF ' + questions.length;
    helperProgress.style.width = ((currentQuestion + 1) / questions.length * 100) + '%';
    helperOptions.textContent = '';
    current.options.forEach(function (option) {
      var button = document.createElement('button'); button.type = 'button'; button.className = 'helper-option'; button.textContent = option[1];
      button.addEventListener('click', function () {
        answers[currentQuestion] = option[0];
        if (currentQuestion < questions.length - 1) { currentQuestion += 1; renderHelper(); var first = $('.helper-option', helperOptions); if (first) first.focus(); }
        else showHelperResult();
      });
      helperOptions.appendChild(button);
    });
  }
  function showHelperResult() {
    if (!helperResult) return;
    var urgent = answers[3] === 'urgent';
    $('#resultTitle').textContent = urgent ? 'Please contact a professional promptly' : 'A helpful next step is a conversation';
    $('#resultBody').textContent = urgent
      ? 'This guide cannot assess an urgent concern. Please contact a qualified dental professional or local emergency service promptly. If you have trouble breathing, seek emergency help now.'
      : 'Your answers are only a starting point. A qualified dental professional can listen, examine your situation and discuss what options may suit you. This guide cannot tell you which treatment you need.';
    helperOptions.hidden = true;
    helperQuestion.hidden = true;
    helperResult.hidden = false;
  }
  if (helperOptions) renderHelper();
  var restartHelper = $('#restartHelper');
  if (restartHelper) restartHelper.addEventListener('click', function () {
    answers = []; currentQuestion = 0; helperOptions.hidden = false; helperQuestion.hidden = false; helperResult.hidden = true; renderHelper();
    var first = $('.helper-option', helperOptions); if (first) first.focus();
  });

  // Date selection and sample availability. Sunday is not a sample clinic day.
  var dateInput = $('#appointmentDate'), slotsHost = $('#timeSlots'), selectedTime = $('#selectedTime'), slotHint = $('#slotHint'), timeError = $('#timeError');
  var allSlots = ['09:00','10:00','11:00','13:00','14:00','15:00','16:00'];
  function dateInKolkata() {
    var parts = new Intl.DateTimeFormat('en-CA', {timeZone:'Asia/Kolkata',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
    var get = function (type) { return parts.find(function (part) { return part.type === type; }).value; };
    return get('year') + '-' + get('month') + '-' + get('day');
  }
  function renderSlots() {
    if (!dateInput || !slotsHost) return;
    slotsHost.textContent = ''; selectedTime.value = ''; if (timeError) timeError.textContent = '';
    if (!dateInput.value) { slotHint.textContent = 'Select a date to view sample time slots.'; return; }
    var chosenDate = dateInput.value;
    if (chosenDate < dateInKolkata()) { slotHint.textContent = 'Please choose today or a future date.'; return; }
    var dateParts = chosenDate.split('-').map(Number);
    var date = new Date(Date.UTC(dateParts[0], dateParts[1] - 1, dateParts[2]));
    if (date.getUTCDay() === 0) { slotHint.textContent = 'The sample clinic is closed on Sundays. Choose another date.'; return; }
    var day = Number(chosenDate.slice(-2));
    var takenSet = day % 3 === 0 ? ['10:00','14:00'] : (day % 3 === 1 ? ['09:00','13:00','16:00'] : ['11:00','15:00']);
    slotHint.textContent = 'Choose one sample time. Greyed-out times are shown as unavailable in this demo.';
    allSlots.forEach(function (slot) {
      var button = document.createElement('button'); button.type = 'button'; button.className = 'time-slot'; button.textContent = formatSlot(slot);
      if (takenSet.indexOf(slot) !== -1) { button.disabled = true; button.setAttribute('aria-label', formatSlot(slot) + ', sample slot unavailable'); button.title = 'Sample slot unavailable'; }
      else {
        button.setAttribute('aria-pressed', 'false');
        button.addEventListener('click', function () {
          selectedTime.value = slot;
          $$('.time-slot:not(:disabled)', slotsHost).forEach(function (other) { var active = other === button; other.classList.toggle('selected', active); other.setAttribute('aria-pressed', String(active)); });
          if (timeError) timeError.textContent = '';
        });
      }
      slotsHost.appendChild(button);
    });
  }
  function formatSlot(slot) {
    var pieces = slot.split(':'); var hour = Number(pieces[0]); var minute = pieces[1]; var suffix = hour >= 12 ? 'pm' : 'am';
    hour = hour % 12 || 12; return hour + (minute === '00' ? '' : ':' + minute) + ' ' + suffix;
  }
  if (dateInput) { dateInput.min = dateInKolkata(); dateInput.addEventListener('change', renderSlots); dateInput.addEventListener('input', renderSlots); }

  var form = $('#appointmentForm'), confirmation = $('#confirmationCard'), formError = $('#formError');
  if (form) form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (formError) formError.textContent = '';
    if (!form.reportValidity()) return;
    if (!dateInput.value || dateInput.value < dateInKolkata()) { if (formError) formError.textContent = 'Choose today or a future sample appointment date.'; dateInput.focus(); return; }
    var selectedDateParts = dateInput.value.split('-').map(Number);
    if (new Date(Date.UTC(selectedDateParts[0], selectedDateParts[1] - 1, selectedDateParts[2])).getUTCDay() === 0) { if (formError) formError.textContent = 'The sample clinic is closed on Sundays. Please choose another date.'; dateInput.focus(); return; }
    if (!selectedTime.value) { if (timeError) timeError.textContent = 'Choose one of the available sample time slots.'; var firstAvailable = $('.time-slot:not(:disabled)', slotsHost); if (firstAvailable) firstAvailable.focus(); return; }
    var name = $('#patientName').value.trim();
    $('#confirmationName').textContent = name.split(/\s+/)[0];
    $('#confirmationDate').textContent = new Intl.DateTimeFormat('en-IN', {timeZone:'UTC',weekday:'long',day:'numeric',month:'long',year:'numeric'}).format(new Date(Date.UTC(selectedDateParts[0], selectedDateParts[1] - 1, selectedDateParts[2], 12)));
    $('#confirmationTime').textContent = formatSlot(selectedTime.value) + ' · sample';
    $('#confirmationReason').textContent = $('#visitReason').value || 'General appointment · sample';
    form.hidden = true; confirmation.hidden = false; confirmation.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});
  });
  var editAppointment = $('#editAppointment');
  if (editAppointment) editAppointment.addEventListener('click', function () { confirmation.hidden = true; form.hidden = false; $('#patientName').focus(); });
})();
