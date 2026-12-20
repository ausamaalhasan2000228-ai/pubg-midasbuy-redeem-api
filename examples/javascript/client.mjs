// Node.js 22+. Keep the token on the server.
function required(name) {
  const value = process.env[name];
  if (!value?.trim() || /[\r\n]/.test(value)) throw new Error('Set ' + name);
  return value;
}

async function run(action) {
  if (!['health', 'status', 'redeem'].includes(action)) throw new Error('Choose health, status or redeem');
  const headers = { Accept: 'application/json' };
  let path = '/v2/health', orderId, body;
  if (action !== 'health') {
    orderId = required('ORDER_ID');
    if (!/^[A-Za-z0-9_-][A-Za-z0-9._:-]{0,127}$/.test(orderId)) throw new Error('Invalid ORDER_ID');
    headers.Authorization = 'Bearer ' + required('WORLDAPI_TOKEN');
    path = '/v2/orders/' + orderId;
  }
  if (action === 'redeem') {
    const { CODE_OVERRIDE, DENOMINATION } = process.env;
    if (!!CODE_OVERRIDE === !!DENOMINATION) throw new Error('Set exactly one of CODE_OVERRIDE and DENOMINATION');
    const order = { orderId, playerId: required('PLAYER_ID'), gameId: 'pubg_mobile',
                    webhookUrl: required('WEBHOOK_URL') };
    if (CODE_OVERRIDE) order.codeOverride = required('CODE_OVERRIDE');
    else if (/^[1-9][0-9]*$/.test(DENOMINATION) && Number.isSafeInteger(Number(DENOMINATION))) {
      order.denomination = Number(DENOMINATION);
    } else throw new Error('Invalid DENOMINATION');
    path = '/v2/redeem';
    headers['Content-Type'] = 'application/json';
    body = JSON.stringify(order);
  }
  const response = await fetch('https://worldapi.site' + path, {
    method: body ? 'POST' : 'GET', headers, body, redirect: 'error', signal: AbortSignal.timeout(20000)
  }).catch(() => { throw new Error('No confirmed response. Check the same order ID.'); });
  if (response.status !== (body ? 202 : 200)) throw new Error('HTTP ' + response.status + '. Check the error guide.');
  const result = await response.json().catch(() => { throw new Error('Invalid response. Check the same order ID.'); });
  const { orderId: id, status, statusUrl, httpStatus, webhookStatus, webhookAttempts } = result;
  console.log(JSON.stringify({ orderId: id, status, statusUrl, httpStatus, webhookStatus, webhookAttempts }));
}

run(process.argv[2] ?? 'health').catch(err => {
  console.error(err.message);
  process.exitCode = 1;
});
