<?php
// PHP 8.1+ CLI with ext-curl.
declare(strict_types=1);

function fail(string $message): never {
    fwrite(STDERR, $message . PHP_EOL);
    exit(1);
}

function required(string $name): string {
    $value = getenv($name);
    if ($value === false || trim($value) === '' || strpbrk($value, "\r\n") !== false) {
        fail("Set $name to a nonempty single-line value");
    }
    return $value;
}

$action = $argv[1] ?? 'health';
if (!in_array($action, ['health', 'status', 'redeem'], true)) {
    fail('Choose health, status or redeem');
}
$headers = ['Accept: application/json'];
$path = '/v2/health';
$body = null;
if ($action !== 'health') {
    $order = required('ORDER_ID');
    if (!preg_match('/^[A-Za-z0-9_-][A-Za-z0-9._:-]{0,127}$/D', $order)) {
        fail('Invalid ORDER_ID');
    }
    $headers[] = 'Authorization: Bearer ' . required('WORLDAPI_TOKEN');
    $path = '/v2/orders/' . $order;
}
if ($action === 'redeem') {
    $code = (string) getenv('CODE_OVERRIDE');
    $amount = (string) getenv('DENOMINATION');
    if (($code === '') === ($amount === '')) {
        fail('Set exactly one of CODE_OVERRIDE and DENOMINATION');
    }
    $data = ['orderId' => $order, 'playerId' => required('PLAYER_ID'),
             'gameId' => 'pubg_mobile', 'webhookUrl' => required('WEBHOOK_URL')];
    if ($code !== '') {
        $data['codeOverride'] = required('CODE_OVERRIDE');
    } elseif (preg_match('/^[1-9][0-9]*$/D', $amount) && (string)(int)$amount === $amount) {
        $data['denomination'] = (int) $amount;
    } else {
        fail('Invalid DENOMINATION');
    }
    $body = json_encode($data);
    if ($body === false) fail('Invalid JSON input');
    $headers[] = 'Content-Type: application/json';
    $path = '/v2/redeem';
}

$ch = curl_init('https://worldapi.site' . $path);
curl_setopt_array($ch, [
    CURLOPT_RETURNTRANSFER => true,
    CURLOPT_FOLLOWLOCATION => false,
    CURLOPT_TIMEOUT => 20,
    CURLOPT_HTTPHEADER => $headers,
]);
if ($body !== null) curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
$raw = curl_exec($ch);
$status = curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
if ($raw === false) fail('No confirmed response. Check the same order ID.');
if ($status !== ($body === null ? 200 : 202)) fail("HTTP $status. Check the error guide.");
$result = json_decode($raw, true);
if (!is_array($result)) fail('Invalid response. Check the same order ID.');
$fields = ['orderId', 'status', 'statusUrl', 'httpStatus', 'webhookStatus', 'webhookAttempts'];
echo json_encode(array_intersect_key($result, array_flip($fields))) . PHP_EOL;
