const menuButton=document.querySelector('.menu-toggle');
const nav=document.querySelector('.topbar nav');
menuButton.addEventListener('click',()=>{const isOpen=nav.classList.toggle('open');menuButton.setAttribute('aria-expanded',String(isOpen));menuButton.setAttribute('aria-label',isOpen?'Close navigation':'Open navigation')});
nav.querySelectorAll('a').forEach(link=>link.addEventListener('click',()=>{nav.classList.remove('open');menuButton.setAttribute('aria-expanded','false');menuButton.setAttribute('aria-label','Open navigation')}));
document.querySelector('#interest-form').addEventListener('submit',event=>{event.preventDefault();const choice=document.querySelector('#interest').value;document.querySelector('#form-result').textContent=`Great choice. ${choice === 'I’m not sure yet' ? 'We can help you explore a comfortable first step.' : `Ask us about trying ${choice}.`} This is a demo—no message was sent.`});
