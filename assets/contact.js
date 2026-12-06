'use strict';

// Public browser configuration for the original formulario-clarosur template.
const contactEmail = {
  service_id: 'service_yy76iay',
  template_id: 'template_tjnet8s',
  user_id: 'kDFbozqH1THWp3UdO',
};

const attributionKeys = new Set([
  'utm_id', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
  'utm_source_platform', 'utm_creative_format', 'utm_marketing_tactic',
  'gclid', 'gbraid', 'wbraid', 'gad_source', 'gad_campaignid', 'fbclid', 'msclkid',
]);

function contactPageUrl() {
  const query = new URLSearchParams();
  for (const [key, value] of new URLSearchParams(location.search)) {
    if (attributionKeys.has(key)) query.append(key, value);
  }
  const page = `${location.origin}${location.pathname.replace(/\/$/, '')}`;
  const attribution = query.toString();
  return attribution ? `${page}?${attribution}` : page;
}

function contactFieldError({ name: field, required, validity }, value) {
  if (!value && !required) return '';
  if (field === 'name' && !value) return 'Por favor ingresa tu nombre';
  if (field === 'email') {
    if (!value) return 'Por favor ingresa tu email';
    if (validity.typeMismatch || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      return 'Por favor ingresa un email válido';
    }
  }
  if (field === 'phone') {
    if (!value) return 'Por favor ingresa tu teléfono';
    if (value.length < 7) return "El número debe tener al menos 6 dígitos después del '+'";
    if (value.length > 13) return "El número no puede tener más de 12 dígitos después del '+'";
    if (!/^\+\d+$/.test(value)) return "Debe comenzar con '+' seguido solo de números";
  }
  if (field === 'message' && !value) return 'Por favor describe tu proyecto';
  return '';
}

let contactSending = false;
const contactForms = [...document.querySelectorAll('[data-contact-form]')];
const submitLabels = new Map(contactForms.map((form) => {
  const button = form.querySelector('button[type="submit"]');
  return [button, button.textContent.trim()];
}));

function setContactSending(sending) {
  contactSending = sending;
  for (const [button, label] of submitLabels) {
    button.disabled = sending;
    button.textContent = sending ? 'Enviando…' : label;
  }
}

contactForms.forEach((form) => {
  const fallback = form.nextElementSibling;
  const status = fallback.nextElementSibling;
  const fields = ['name', 'email', 'phone', 'message'].map((key) => form.elements.namedItem(key)).filter(Boolean);
  let tried = false;
  let confirmationSeen = false;

  // Retire the element GTM observed while keeping the confirmation text visible.
  const confirmationObserver = new IntersectionObserver((entries, observer) => {
    for (const entry of entries) {
      if (entry.intersectionRatio >= 0.5) confirmationSeen = true;
      else if (confirmationSeen) {
        observer.disconnect();
        entry.target.replaceWith(entry.target.textContent);
        break;
      }
    }
  }, { threshold: 0.5 });

  function validate(field) {
    const error = contactFieldError(field, field.value.trim());
    if (!field.dataset.error) return !error;
    const label = document.getElementById(field.dataset.error);
    label.textContent = error;
    label.hidden = !error;
    field.setAttribute('aria-invalid', String(Boolean(error)));
    if (error) field.setAttribute('aria-describedby', label.id);
    else field.removeAttribute('aria-describedby');
    return !error;
  }

  function showStatus(text, confirmed = false) {
    confirmationObserver.disconnect();
    confirmationObserver.takeRecords();
    confirmationSeen = false;
    if (!confirmed) {
      status.textContent = text;
      return;
    }

    const confirmation = document.createElement('span');
    confirmation.className = 'success';
    confirmation.textContent = text;
    status.replaceChildren(confirmation);
    confirmationObserver.observe(confirmation);
  }

  fields.forEach((field) => field.addEventListener('input', () => {
    if (tried) validate(field);
  }));

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (contactSending) return;
    showStatus('');
    tried = true;
    const invalid = fields.filter((field) => !validate(field));
    if (invalid.length) {
      invalid[0].focus();
      return;
    }

    const values = new FormData(form);
    const [name, email, phone, message] = ['name', 'email', 'phone', 'message']
      .map((key) => String(values.get(key) ?? '').trim());
    const lines = [
      'Nueva solicitud de cotización desde el sitio de Clarosur.', '',
      `Página: ${contactPageUrl()}`, '', `Nombre: ${name}`, `Correo: ${email}`,
    ];
    if (phone) lines.push(`Teléfono: ${phone}`);
    if (message) lines.push('', 'Mensaje:', message);

    const request = new AbortController();
    const timeout = setTimeout(() => request.abort(), 15000);
    setContactSending(true);
    form.setAttribute('aria-busy', 'true');
    fields.forEach((field) => { field.readOnly = true; });
    showStatus('Enviando...');
    fallback.hidden = true;

    try {
      const response = await fetch('https://api.emailjs.com/api/v1.0/email/send', {
        method: 'POST',
        signal: request.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...contactEmail,
          template_params: {
            from_name: name,
            to_name: name,
            to_email: email,
            reply_to: email,
            to_phone: phone,
            message: lines.join('\n'),
          },
        }),
      });
      if (!response.ok) throw new Error('EmailJS no pudo completar el envío.');
      form.reset();
      tried = false;
      showStatus('¡Gracias! Te contactaremos pronto.', true);
    } catch {
      showStatus(request.signal.aborted
        ? 'No pudimos confirmar el envío. Puedes escribirnos por correo.'
        : 'Ocurrió un error al enviar el formulario. Intenta nuevamente.');
      fallback.hidden = false;
    } finally {
      clearTimeout(timeout);
      fields.forEach((field) => { field.readOnly = false; });
      form.removeAttribute('aria-busy');
      setContactSending(false);
    }
  });

  form.hidden = false;
  fallback.hidden = true;
});
