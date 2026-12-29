<?php
/**
 * Huizhong Wire Mesh — inquiry handler (PHP 7.0+, no dependencies).
 * Receives the English site contact form (AJAX or normal POST), validates it,
 * writes a CSV log, emails the sales team and sends an auto-reply to the buyer.
 *
 * Configure the three constants below after uploading to your server.
 */

// ---------------------------------------------------------------- CONFIG
$TO_EMAIL   = 'aihuizhong888@qq.com';          // where inquiries are delivered (change to sales@aihuizhong.com when ready)
$TO_NAME    = 'Huizhong Wire Mesh Sales';
$FROM_EMAIL = 'noreply@' . (isset($_SERVER['SERVER_NAME']) ? preg_replace('/^www\./', '', $_SERVER['SERVER_NAME']) : 'aihuizhong.com');
$AUTO_REPLY = true;                            // send a confirmation email to the buyer
$LOG_FILE   = __DIR__ . '/inquiry-log.csv';    // protected by .htaccess
$UPLOAD_DIR = __DIR__ . '/uploads/inquiries'; // drawing uploads (script execution blocked by uploads/.htaccess)
$MAX_UPLOAD = 8 * 1024 * 1024;                 // 8 MB per drawing
// Optional instant notification. Works with WeCom (企业微信) group robot or DingTalk robot webhooks.
// Leave empty to disable. Example: 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxx'
$WEBHOOK    = '';
$SITE_URL   = 'https://www.aihuizhong.com/en/';
$WHATSAPP   = '+86 132 9222 0020';

// ---------------------------------------------------------------- helpers
function respond($ok, $message, $status = 200) {
    if (!headers_sent()) {
        http_response_code($status);
        header('Content-Type: application/json; charset=utf-8');
        header('X-Content-Type-Options: nosniff');
    }
    echo json_encode(array('ok' => $ok, 'message' => $message), JSON_UNESCAPED_UNICODE);
    exit;
}

function clean($key, $max = 300) {
    $v = isset($_POST[$key]) ? (string) $_POST[$key] : '';
    $v = str_replace(array("\r", "\0"), '', $v);
    $v = trim(strip_tags($v));
    if (function_exists('mb_substr')) {
        $v = mb_substr($v, 0, $max, 'UTF-8');
    } else {
        $v = substr($v, 0, $max);
    }
    return $v;
}

function one_line($v) {
    return trim(preg_replace('/\s+/', ' ', $v));
}

function post_webhook($url, $text) {
    if (!$url) return;
    $payload = (strpos($url, 'qyapi.weixin.qq.com') !== false)
        ? array('msgtype' => 'text', 'text' => array('content' => $text))
        : array('msgtype' => 'text', 'text' => array('content' => $text));
    $ch = curl_init($url);
    curl_setopt_array($ch, array(
        CURLOPT_POST => true,
        CURLOPT_POSTFIELDS => json_encode($payload, JSON_UNESCAPED_UNICODE),
        CURLOPT_HTTPHEADER => array('Content-Type: application/json'),
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_TIMEOUT => 5,
    ));
    @curl_exec($ch);
    @curl_close($ch);
}

function mail_utf8($to, $subject, $body, $fromEmail, $fromName, $replyTo = '', $attachments = array()) {
    $enc = '=?UTF-8?B?' . base64_encode($subject) . '?=';
    $headers = array();
    $headers[] = 'MIME-Version: 1.0';
    $headers[] = 'From: =?UTF-8?B?' . base64_encode($fromName) . '?= <' . $fromEmail . '>';
    if ($replyTo && filter_var($replyTo, FILTER_VALIDATE_EMAIL)) {
        $headers[] = 'Reply-To: ' . $replyTo;
    }
    if (empty($attachments)) {
        $headers[] = 'Content-Type: text/plain; charset=UTF-8';
        $headers[] = 'Content-Transfer-Encoding: 8bit';
        return @mail($to, $enc, $body, implode("\r\n", $headers), '-f' . $fromEmail);
    }
    $boundary = '=_hz_' . md5(uniqid('', true));
    $headers[] = 'Content-Type: multipart/mixed; boundary="' . $boundary . '"';
    $msg = "--{$boundary}\r\nContent-Type: text/plain; charset=UTF-8\r\nContent-Transfer-Encoding: 8bit\r\n\r\n" . $body . "\r\n";
    foreach ($attachments as $a) {
        if (empty($a['path']) || !is_file($a['path'])) continue;
        $data = chunk_split(base64_encode(file_get_contents($a['path'])));
        $fn = '=?UTF-8?B?' . base64_encode($a['name']) . '?=';
        $mime = !empty($a['mime']) ? $a['mime'] : 'application/octet-stream';
        $msg .= "--{$boundary}\r\nContent-Type: {$mime}; name=\"{$fn}\"\r\nContent-Transfer-Encoding: base64\r\nContent-Disposition: attachment; filename=\"{$fn}\"\r\n\r\n{$data}\r\n";
    }
    $msg .= "--{$boundary}--";
    return @mail($to, $enc, $msg, implode("\r\n", $headers), '-f' . $fromEmail);
}

// ---------------------------------------------------------------- request checks
if (!isset($_SERVER['REQUEST_METHOD']) || strtoupper($_SERVER['REQUEST_METHOD']) !== 'POST') {
    respond(false, 'Method not allowed.', 405);
}

// Honeypot: hidden field "website" must stay empty. Pretend success for bots.
if (isset($_POST['website']) && trim((string) $_POST['website']) !== '') {
    respond(true, 'Thank you — your inquiry has been sent. We will reply within 24 working hours.');
}

$name     = clean('name', 80);
$email    = clean('email', 120);
$company  = clean('company', 120);
$country  = clean('country', 80);
$phone    = clean('phone', 40);
$quantity = clean('quantity', 80);
$product  = clean('product', 160);
$message  = clean('message', 3000);
$page     = clean('page', 160);
$consent  = isset($_POST['consent']) ? (string) $_POST['consent'] : '';

if ($name === '' || $email === '' || $message === '') {
    respond(false, 'Please fill in your name, email and message.', 422);
}
if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    respond(false, 'Please enter a valid email address.', 422);
}
if ($consent !== '1') {
    respond(false, 'Please agree to the Privacy Policy so we can reply to your inquiry.', 422);
}

$ip = isset($_SERVER['REMOTE_ADDR']) ? $_SERVER['REMOTE_ADDR'] : '';
$ua = isset($_SERVER['HTTP_USER_AGENT']) ? substr($_SERVER['HTTP_USER_AGENT'], 0, 200) : '';
$now = date('Y-m-d H:i:s');
$ref = 'HZ-' . date('Ymd-His') . '-' . strtoupper(substr(md5($email . $now), 0, 4));

// ---------------------------------------------------------------- 0) drawing upload (optional)
$ALLOWED_EXT = array(
    'pdf' => 'application/pdf', 'jpg' => 'image/jpeg', 'jpeg' => 'image/jpeg', 'png' => 'image/png',
    'webp' => 'image/webp', 'dwg' => 'application/acad', 'dxf' => 'application/dxf', 'zip' => 'application/zip',
);
$drawingName = '';
$drawingPath = '';
$drawingSize = 0;
$drawingMime = '';
if (!empty($_FILES['drawing']) && is_array($_FILES['drawing']) && isset($_FILES['drawing']['error'])
    && $_FILES['drawing']['error'] !== UPLOAD_ERR_NO_FILE) {
    $f = $_FILES['drawing'];
    if ($f['error'] !== UPLOAD_ERR_OK) {
        if ($f['error'] === UPLOAD_ERR_INI_SIZE || $f['error'] === UPLOAD_ERR_FORM_SIZE) {
            respond(false, 'The drawing is larger than the server allows (max 8 MB). Please send a smaller file or email it to us.', 422);
        }
        respond(false, 'The drawing could not be uploaded. Please try again, or send it by email / WhatsApp.', 422);
    }
    if ($f['size'] <= 0 || $f['size'] > $MAX_UPLOAD) {
        respond(false, 'The drawing must be smaller than 8 MB.', 422);
    }
    $orig = basename((string) $f['name']);
    $ext = strtolower(pathinfo($orig, PATHINFO_EXTENSION));
    if (!isset($ALLOWED_EXT[$ext])) {
        respond(false, 'Unsupported drawing format. Allowed: PDF, JPG, PNG, WEBP, DWG, DXF or ZIP.', 422);
    }
    if (!is_dir($UPLOAD_DIR)) {
        @mkdir($UPLOAD_DIR, 0755, true);
    }
    $safe = 'inquiry-' . date('Ymd-His') . '-' . substr(md5(uniqid('', true)), 0, 8) . '.' . $ext;
    $dest = $UPLOAD_DIR . '/' . $safe;
    if (!@move_uploaded_file($f['tmp_name'], $dest)) {
        respond(false, 'The drawing could not be saved on the server. Please send it by email / WhatsApp.', 500);
    }
    $drawingPath = $dest;
    $drawingName = substr(preg_replace('/[^\w.\- ()\[\]]+/', '_', $orig), 0, 120);
    $drawingSize = (int) $f['size'];
    $drawingMime = $ALLOWED_EXT[$ext];
}

// ---------------------------------------------------------------- 1) CSV log
$isNew = !file_exists($LOG_FILE);
if ($fh = @fopen($LOG_FILE, 'a')) {
    @flock($fh, LOCK_EX);
    if ($isNew) {
        fwrite($fh, "\xEF\xBB\xBF");
        fputcsv($fh, array('ref', 'datetime', 'name', 'email', 'company', 'country', 'phone', 'quantity', 'product', 'message', 'page', 'ip', 'consent', 'drawing'));
    }
    fputcsv($fh, array($ref, $now, $name, $email, $company, $country, $phone, $quantity, $product, $message, $page, $ip, 'yes', $drawingName !== '' ? $drawingName . ' (' . round($drawingSize / 1024) . ' KB)' : ''));
    @flock($fh, LOCK_UN);
    fclose($fh);
}

// ---------------------------------------------------------------- 2) notification email to sales
$subject = 'New inquiry ' . $ref . ($product !== '' ? ' — ' . $product : '') . ' — ' . $name . ($country !== '' ? ' (' . $country . ')' : '');
$lines = array(
    'New inquiry from the English website',
    '----------------------------------------',
    'Reference : ' . $ref,
    'Time (server): ' . $now,
    'Name      : ' . $name,
    'Email     : ' . $email,
    'Company   : ' . ($company !== '' ? $company : '-'),
    'Country   : ' . ($country !== '' ? $country : '-'),
    'Phone/WA  : ' . ($phone !== '' ? $phone : '-'),
    'Quantity  : ' . ($quantity !== '' ? $quantity : '-'),
    'Product   : ' . ($product !== '' ? $product : '-'),
    'Page      : ' . $SITE_URL . ltrim($page, '/'),
    'IP        : ' . $ip,
    'Drawing   : ' . ($drawingName !== '' ? $drawingName . ' (' . round($drawingSize / 1024) . ' KB, attached)' : '-'),
    '',
    'Message:',
    $message,
    '',
    '----------------------------------------',
    'Reply directly to this email to answer the buyer.',
);
$mailBody = implode("\n", $lines);
$attachments = array();
if ($drawingPath !== '') {
    $attachments[] = array('path' => $drawingPath, 'name' => $drawingName, 'mime' => $drawingMime);
}
$sent = mail_utf8($TO_EMAIL, $subject, $mailBody, $FROM_EMAIL, 'Huizhong Website', $email, $attachments);

// ---------------------------------------------------------------- 3) instant webhook reminder
if ($WEBHOOK) {
    $short = "New website inquiry {$ref}\n{$name}" . ($company !== '' ? " / {$company}" : '') . ($country !== '' ? " ({$country})" : '')
           . "\nEmail: {$email}" . ($phone !== '' ? "\nPhone: {$phone}" : '') . ($product !== '' ? "\nProduct: {$product}" : '')
           . ($quantity !== '' ? "\nQty: {$quantity}" : '') . ($drawingName !== '' ? "\nDrawing: {$drawingName}" : '') . "\n" . mb_substr($message, 0, 300);
    post_webhook($WEBHOOK, $short);
}

// ---------------------------------------------------------------- 4) auto-reply to the buyer
if ($AUTO_REPLY) {
    $replySubject = 'Thank you for your inquiry — Huizhong Wire Mesh (' . $ref . ')';
    $reply = "Dear {$name},\n\n"
           . "Thank you for contacting Hebei Huizhong Wire Mesh Products Co., Ltd. We have received your inquiry and our sales team will reply with price and lead time within 24 working hours (Monday to Saturday, 8:30-18:00 GMT+8).\n\n"
           . "Your reference: {$ref}\n"
           . ($product !== '' ? "Product: {$product}\n" : '')
           . ($quantity !== '' ? "Quantity: {$quantity}\n" : '')
           . ($drawingName !== '' ? "Drawing received: {$drawingName}\n" : '')
           . "\nYour message:\n{$message}\n\n"
           . "For a faster reply you can also message us on WhatsApp at {$WHATSAPP} and quote your reference number.\n\n"
           . "Best regards,\n"
           . "Sales Team\n"
           . "Hebei Huizhong Wire Mesh Products Co., Ltd.\n"
           . "Anping County, Hengshui, Hebei, China\n"
           . "Website: {$SITE_URL}\n"
           . "WhatsApp: {$WHATSAPP}\n";
    mail_utf8($email, $replySubject, $reply, $FROM_EMAIL, 'Huizhong Wire Mesh', $TO_EMAIL);
}

// ---------------------------------------------------------------- 5) respond
if (!$sent) {
    // The inquiry is safely logged and visible in the CSV even if mail() failed.
    respond(true, 'Thank you — your inquiry has been recorded (reference ' . $ref . '). Our team will contact you within 24 working hours. You can also message us on WhatsApp ' . $WHATSAPP . ' quoting ' . $ref . '.');
}
respond(true, 'Thank you — your inquiry has been sent (reference ' . $ref . '). A confirmation email is on its way, and our team will reply within 24 working hours.');
