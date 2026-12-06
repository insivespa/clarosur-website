'use strict';

// These identifiers are the public browser configuration of the existing campaign forms.
const campaignEmail = {
  service_id: 'service_yy76iay',
  template_id: 'template_tjnet8s',
  user_id: 'kDFbozqH1THWp3UdO',
};

const attributionKeys = new Set([
  'utm_id', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
  'utm_source_platform', 'utm_creative_format', 'utm_marketing_tactic',
  'gclid', 'gbraid', 'wbraid', 'gad_source', 'gad_campaignid', 'fbclid', 'msclkid',
]);

function campaignPageUrl() {
  const query = new URLSearchParams();
  for (const [key, value] of new URLSearchParams(location.search)) {
    if (attributionKeys.has(key)) query.append(key, value);
  }
  const page = `${location.origin}${location.pathname.replace(/\/$/, '')}`;
  const attribution = query.toString();
  return attribution ? `${page}?${attribution}` : page;
}

function campaignFieldError(field, value) {
  if (field === 'name' && !value) return 'Por favor ingresa tu nombre';
  if (field === 'email') {
    if (!value) return 'Por favor ingresa tu email';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) return 'Por favor ingresa un email válido';
  }
  if (field === 'phone') {
    if (!value) return 'Por favor ingresa tu teléfono';
    if (value.length < 7) return "El número debe tener al menos 6 dígitos después del '+'";
    if (value.length > 13) return "El número no puede tener más de 12 dígitos después del '+'";
    if (!/^\+\d+$/.test(value)) return "Debe comenzar con '+' seguido solo de números";
  }
  return '';
}

let campaignSending = false;
const campaignForms = [...document.querySelectorAll('[data-campaign-form]')];
const submitLabels = new Map(campaignForms.map((form) => {
  const button = form.querySelector('button[type="submit"]');
  return [button, button.textContent.trim()];
}));

function setCampaignSending(sending) {
  campaignSending = sending;
  for (const [button, label] of submitLabels) {
    button.disabled = sending;
    button.textContent = sending ? 'Enviando…' : label;
  }
}

campaignForms.forEach((form) => {
  const fallback = form.nextElementSibling;
  const status = fallback.nextElementSibling;
  const fields = ['name', 'email', 'phone'].map((key) => form.elements.namedItem(key));
  const editableFields = [...fields, form.elements.namedItem('message')];
  let tried = false;

  function validate(field) {
    const error = campaignFieldError(field.name, field.value.trim());
    const label = document.getElementById(field.dataset.error);
    label.textContent = error;
    label.hidden = !error;
    field.setAttribute('aria-invalid', String(Boolean(error)));
    if (error) field.setAttribute('aria-describedby', label.id);
    else field.removeAttribute('aria-describedby');
    return !error;
  }

  function showStatus(text) {
    status.textContent = text;
  }

  fields.forEach((field) => field.addEventListener('input', () => {
    if (tried) validate(field);
  }));

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    if (campaignSending) return;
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
      'Nuevo contacto desde el formulario de landing.', '',
      `📍 Página: ${campaignPageUrl()}`, '', `🧑 Nombre: ${name}`, `📧 Email: ${email}`, `📱 Teléfono: ${phone}`,
    ];
    if (message) lines.push(`✉️ Mensaje: ${message}`);

    const request = new AbortController();
    const timeout = setTimeout(() => request.abort(), 15000);
    setCampaignSending(true);
    form.setAttribute('aria-busy', 'true');
    editableFields.forEach((field) => { field.readOnly = true; });
    showStatus('Enviando...');
    fallback.hidden = true;

    try {
      const response = await fetch('https://api.emailjs.com/api/v1.0/email/send', {
        method: 'POST',
        signal: request.signal,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...campaignEmail,
          template_params: {
            from_name: name,
            to_name: name,
            to_email: email,
            reply_to: email,
            to_phone: phone,
            message: lines.join('\n'),
            ...(form.closest('#inicio') ? { service: '', budget: '' } : {}),
          },
        }),
      });
      if (!response.ok) throw new Error('EmailJS no pudo completar el envío.');
      form.reset();
      tried = false;
      showStatus('¡Gracias! Te contactaremos pronto.');
    } catch {
      showStatus(request.signal.aborted
        ? 'No pudimos confirmar el envío. Puedes contactar por WhatsApp.'
        : 'Ocurrió un error al enviar el formulario. Intenta nuevamente.');
      fallback.hidden = false;
    } finally {
      clearTimeout(timeout);
      editableFields.forEach((field) => { field.readOnly = false; });
      form.removeAttribute('aria-busy');
      setCampaignSending(false);
    }
  });

  form.hidden = false;
  fallback.hidden = true;
});
