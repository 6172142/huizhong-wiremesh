/**
 * Cloudflare Pages Function — POST /api/inquiry
 *
 * Receives the English site inquiry form (multipart/form-data, AJAX),
 * validates it, e-mails the sales team with the drawing attached (Resend API),
 * optionally pushes an instant reminder to a WeCom / DingTalk / Feishu bot,
 * and sends an auto-reply to the buyer.
 *
 * Environment variables (Pages project → Settings → Variables and Secrets):
 *   RESEND_API_KEY    (secret, required for e-mail)   e.g. re_xxxxxxxx
 *   INQUIRY_TO        sales inbox, comma separated    e.g. aihuizhong888@qq.com,sales@huizhongwiremesh.com
 *   INQUIRY_FROM      verified sender on Resend       e.g. Huizhong Website <inquiry@huizhongwiremesh.com>
 *   AUTO_REPLY        "1" (default) to send the buyer a confirmation, "0" to disable
 *   WEBHOOK_URL       optional. WeCom / DingTalk / Feishu group robot webhook
 *   TURNSTILE_SECRET  optional. If set, a Turnstile token (field "cf-turnstile-response") is required
 *   SITE_URL          optional. Default https://huizhongwiremesh.com/
 *   WHATSAPP          optional. Default +86 132 9222 0020
 */

const MAX_UPLOAD = 8 * 1024 * 1024; // 8 MB
const ALLOWED_EXT = {
  pdf: 'application/pdf',
  jpg: 'image/jpeg',
  jpeg: 'image/jpeg',
  png: 'image/png',
  webp: 'image/webp',
  dwg: 'application/acad',
  dxf: 'application/dxf',
  zip: 'application/zip',
};
const DEFAULT_WHATSAPP = '+86 132 9222 0020';
const DEFAULT_SITE_URL = 'https://huizhongwiremesh.com/';

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Cache-Control': 'no-store',
      'X-Content-Type-Options': 'nosniff',
    },
  });
}

function clean(v, max = 300) {
  let s = v == null ? '' : String(v);
  s = s.replace(/[\r\n\0]/g, ' ').replace(/<[^>]*>/g, '').trim();
  if (s.length > max) s = s.slice(0, max);
  return s;
}

function cleanMulti(v, max = 3000) {
  let s = v == null ? '' : String(v);
  s = s.replace(/\r\n?/g, '\n').replace(/\0/g, '').replace(/<[^>]*>/g, '').trim();
  if (s.length > max) s = s.slice(0, max);
  return s;
}

function validEmail(v) {
  return /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]{2,}$/.test(v) && v.length <= 254;
}

function toBase64(buf) {
  const bytes = new Uint8Array(buf);
  let bin = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    bin += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  }
  return btoa(bin);
}

function shortHash(str) {
  let h = 5381;
  for (let i = 0; i < str.length; i++) h = ((h << 5) + h + str.charCodeAt(i)) >>> 0;
  return h.toString(16).toUpperCase().padStart(8, '0').slice(0, 4);
}

function beijingNow() {
  const d = new Date(Date.now() + 8 * 3600 * 1000);
  return d.toISOString().replace('T', ' ').slice(0, 19); // YYYY-MM-DD HH:MM:SS (UTC+8)
}

async function sendResend(env, { to, subject, text, replyTo, attachments }) {
  const payload = {
    from: env.INQUIRY_FROM || 'Huizhong Website <onboarding@resend.dev>',
    to: Array.isArray(to) ? to : [to],
    subject,
    text,
  };
  if (replyTo && validEmail(replyTo)) payload.reply_to = replyTo;
  if (attachments && attachments.length) payload.attachments = attachments;

  const res = await fetch('https://api.resend.com/emails', {
    method: 'POST',
    headers: {
      Authorization: 'Bearer ' + env.RESEND_API_KEY,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    let detail = '';
    try {
      detail = await res.text();
    } catch (e) {}
    throw new Error('Resend ' + res.status + ': ' + detail.slice(0, 300));
  }
  return res.json().catch(() => ({}));
}

async function postWebhook(url, text) {
  if (!url) return;
  let payload;
  if (/open\.feishu\.cn|larksuite\.com/.test(url)) {
    payload = { msg_type: 'text', content: { text } };
  } else {
    // WeCom (企业微信) group robot and DingTalk robot share this shape
    payload = { msgtype: 'text', text: { content: text } };
  }
  try {
    await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
  } catch (e) {
    /* reminder is best-effort — never fail the inquiry because of it */
  }
}

export async function onRequest(context) {
  const { request, env } = context;
  if (request.method !== 'POST') {
    return json({ ok: false, message: 'Method not allowed.' }, 405);
  }
  return handleInquiry(request, env);
}

async function handleInquiry(request, env) {
  const siteUrl = env.SITE_URL || DEFAULT_SITE_URL;
  const whatsapp = env.WHATSAPP || DEFAULT_WHATSAPP;

  let fd;
  try {
    fd = await request.formData();
  } catch (e) {
    return json({ ok: false, message: 'Invalid form submission.' }, 400);
  }

  // Honeypot: hidden field "website" must stay empty. Pretend success for bots.
  if (String(fd.get('website') || '').trim() !== '') {
    return json({ ok: true, message: 'Thank you — your inquiry has been sent. We will reply within 24 working hours.' });
  }

  const name = clean(fd.get('name'), 80);
  const email = clean(fd.get('email'), 120);
  const company = clean(fd.get('company'), 120);
  const country = clean(fd.get('country'), 80);
  const phone = clean(fd.get('phone'), 40);
  const quantity = clean(fd.get('quantity'), 80);
  const product = clean(fd.get('product'), 160);
  const message = cleanMulti(fd.get('message'), 3000);
  const page = clean(fd.get('page'), 160);
  const consent = String(fd.get('consent') || '');

  if (name === '' || email === '' || message === '') {
    return json({ ok: false, message: 'Please fill in your name, email and message.' }, 422);
  }
  if (!validEmail(email)) {
    return json({ ok: false, message: 'Please enter a valid email address.' }, 422);
  }
  if (consent !== '1') {
    return json({ ok: false, message: 'Please agree to the Privacy Policy so we can reply to your inquiry.' }, 422);
  }

  // Optional Cloudflare Turnstile check (only when the secret is configured)
  if (env.TURNSTILE_SECRET) {
    const token = String(fd.get('cf-turnstile-response') || '');
    if (!token) {
      return json({ ok: false, message: 'Please complete the verification and try again.' }, 422);
    }
    const vr = await fetch('https://challenges.cloudflare.com/turnstile/v0/siteverify', {
      method: 'POST',
      body: new URLSearchParams({
        secret: env.TURNSTILE_SECRET,
        response: token,
        remoteip: request.headers.get('CF-Connecting-IP') || '',
      }),
    });
    const vj = await vr.json().catch(() => ({ success: false }));
    if (!vj.success) {
      return json({ ok: false, message: 'Verification failed. Please try again.' }, 422);
    }
  }

  const ip = request.headers.get('CF-Connecting-IP') || '';
  const ua = (request.headers.get('User-Agent') || '').slice(0, 200);
  const now = beijingNow();
  const ref = 'HZ-' + now.replace(/[-: ]/g, '').slice(0, 8) + '-' + now.slice(11, 19).replace(/:/g, '') + '-' + shortHash(email + now);

  // ---- 0) drawing upload (optional)
  let drawingName = '';
  let drawingSize = 0;
  let drawingMime = '';
  let attachment = null;
  const f = fd.get('drawing');
  if (f && typeof f === 'object' && typeof f.arrayBuffer === 'function' && f.size > 0) {
    if (f.size > MAX_UPLOAD) {
      return json({ ok: false, message: 'The drawing must be smaller than 8 MB. Please send a smaller file or e-mail it to us.' }, 422);
    }
    const orig = String(f.name || 'drawing');
    const ext = (orig.split('.').pop() || '').toLowerCase();
    if (!ALLOWED_EXT[ext]) {
      return json({ ok: false, message: 'Unsupported drawing format. Allowed: PDF, JPG, PNG, WEBP, DWG, DXF or ZIP.' }, 422);
    }
    const buf = await f.arrayBuffer();
    drawingName = orig.replace(/[^\w.\- ()\[\]]+/g, '_').slice(0, 120);
    drawingSize = buf.byteLength;
    drawingMime = ALLOWED_EXT[ext];
    attachment = { filename: drawingName, content: toBase64(buf) };
  }

  // ---- 1) notification e-mail to sales
  const toList = String(env.INQUIRY_TO || 'aihuizhong888@qq.com')
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);

  const subject = 'New inquiry ' + ref + (product !== '' ? ' — ' + product : '') + ' — ' + name + (country !== '' ? ' (' + country + ')' : '');
  const lines = [
    'New inquiry from the English website',
    '----------------------------------------',
    'Reference : ' + ref,
    'Time (UTC+8): ' + now,
    'Name      : ' + name,
    'Email     : ' + email,
    'Company   : ' + (company !== '' ? company : '-'),
    'Country   : ' + (country !== '' ? country : '-'),
    'Phone/WA  : ' + (phone !== '' ? phone : '-'),
    'Quantity  : ' + (quantity !== '' ? quantity : '-'),
    'Product   : ' + (product !== '' ? product : '-'),
    'Page      : ' + siteUrl.replace(/\/$/, '') + '/' + String(page).replace(/^\//, ''),
    'IP        : ' + ip,
    'User-Agent: ' + ua,
    'Drawing   : ' + (drawingName !== '' ? drawingName + ' (' + Math.round(drawingSize / 1024) + ' KB, attached)' : '-'),
    '',
    'Message:',
    message,
    '',
    '----------------------------------------',
    'Reply directly to this e-mail to answer the buyer.',
  ];
  const mailBody = lines.join('\n');

  let mailSent = false;
  let mailError = '';
  const hasResend = !!env.RESEND_API_KEY;

  if (hasResend) {
    try {
      await sendResend(env, {
        to: toList,
        subject,
        text: mailBody,
        replyTo: email,
        attachments: attachment ? [attachment] : [],
      });
      mailSent = true;
    } catch (e) {
      mailError = String((e && e.message) || e);
    }
  }

  // ---- 2) instant webhook reminder (WeCom / DingTalk / Feishu robot)
  if (env.WEBHOOK_URL) {
    const short =
      'New website inquiry ' + ref + '\n' + name +
      (company !== '' ? ' / ' + company : '') +
      (country !== '' ? ' (' + country + ')' : '') +
      '\nEmail: ' + email +
      (phone !== '' ? '\nPhone: ' + phone : '') +
      (product !== '' ? '\nProduct: ' + product : '') +
      (quantity !== '' ? '\nQty: ' + quantity : '') +
      (drawingName !== '' ? '\nDrawing: ' + drawingName : '') +
      '\n' + message.slice(0, 300);
    await postWebhook(env.WEBHOOK_URL, short);
  }

  // ---- 3) auto-reply to the buyer
  const autoReply = String(env.AUTO_REPLY == null ? '1' : env.AUTO_REPLY) !== '0';
  if (hasResend && mailSent && autoReply) {
    const replySubject = 'Thank you for your inquiry — Huizhong Wire Mesh (' + ref + ')';
    const replyLines = [
      'Dear ' + name + ',',
      '',
      'Thank you for contacting Hebei Huizhong Wire Mesh Products Co., Ltd. We have received your inquiry and our sales team will reply with price and lead time within 24 working hours (Monday to Saturday, 8:30-18:00 GMT+8).',
      '',
      'Your reference: ' + ref,
    ];
    if (product !== '') replyLines.push('Product: ' + product);
    if (quantity !== '') replyLines.push('Quantity: ' + quantity);
    if (drawingName !== '') replyLines.push('Drawing received: ' + drawingName);
    replyLines.push(
      '',
      'Your message:',
      message,
      '',
      'For a faster reply you can also message us on WhatsApp at ' + whatsapp + ' and quote your reference number.',
      '',
      'Best regards,',
      'Sales Team',
      'Hebei Huizhong Wire Mesh Products Co., Ltd.',
      'Anping County, Hengshui, Hebei, China',
      'Website: ' + siteUrl,
      'WhatsApp: ' + whatsapp,
      ''
    );
    const reply = replyLines.join('\n');
    try {
      await sendResend(env, {
        to: email,
        subject: replySubject,
        text: reply,
        replyTo: toList[0],
      });
    } catch (e) {
      /* the buyer confirmation is best-effort */
    }
  }

  // ---- 4) respond
  if (mailSent) {
    return json({
      ok: true,
      ref,
      message:
        'Thank you — your inquiry has been sent (reference ' + ref + '). ' +
        (autoReply ? 'A confirmation e-mail is on its way, and our' : 'Our') +
        ' team will reply within 24 working hours.',
    });
  }

  // Mail not configured or the provider failed: if a webhook reminder went out, the lead is safe.
  if (env.WEBHOOK_URL && mailError === '' && !hasResend) {
    return json({
      ok: true,
      ref,
      message:
        'Thank you — your inquiry has been received (reference ' + ref + '). Our team will contact you within 24 working hours. You can also message us on WhatsApp ' + whatsapp + '.',
    });
  }

  console.error('inquiry mail failed', ref, mailError || 'RESEND_API_KEY missing');
  return json(
    {
      ok: false,
      ref,
      message:
        'Our e-mail service is temporarily unavailable. Please message us on WhatsApp ' + whatsapp + ' or e-mail aihuizhong888@qq.com and quote ' + ref + '.',
    },
    502
  );
}
