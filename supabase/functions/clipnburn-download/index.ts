// Public website download. Reads the release that clipnburn-updates-v2 already serves to the apps;
// it offers only a correctly signed release whose file is complete.
//   GET          version, size and SHA-256 for the website
//   GET ?file=1  counts the download (time and version only), then sends the visitor to the installer
// Deploy with "Verify JWT" switched off: website visitors have no account.
const HOST = 'https://lyytuzvnkrtxxmtjpdje.supabase.co';
const PUBLIC_N = 'C17D42BA7CF97A7F7870ADAFF6A988C9FC61628F5E5333925218BC5710D9EC6946D8395EF82695F66309BC975485573EFFD1FA014369E35BDE4AF16EA0148CA788800A97FEB1F4623F92567A2AAE2898B4908EEE6AB9D46E9CA7BC596C62FDC363724434363C668211F99E38FC08D8C92A97573B6B015DDB04F910B983F7F730138825F089F6B65463B30152022ABA747EFD66986D3EC72F491A6FC9E114A6F14A7E8D2B4D825E49DAAA00AC1D15EAC914200B629542A9B81D6D71CF32CE8E79D6C2CA07988037ABB51F0067FFF1D67552E0B1F8A8F5FF89D714626322EDD67CC7406480D38F5C60B3B920FB24E2A546B6F9E418D88820BE9A074A6AB5AB81887881F0746F793F744779095AA1990867A1186002ECDF687B9DD07747C8107E9CAD0FB5FC686C330148C86B6B39A445D5DD8B97A476C01F8AF4B6CBBFECBAEB71474486F470B0966AE209A4C298165E4CC5D67490CB1AC5D1B03432B9223D5E0F96D6E2E27F1FB4A4C25BD4CD806B27EACAC7A74C27E4136B077C769EF346E73B';
const CORS = {'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store'};
type Manifest = {version: string; filename: string; size: number; sha256: string; notes: string};

const bytes = (hex: string) => Uint8Array.from(hex.match(/../g)!, x => parseInt(x, 16));
const base64url = (b: Uint8Array) => btoa(String.fromCharCode(...b)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');

async function published(): Promise<{manifest: Manifest; url: string}> {
  const answer = await fetch(HOST + '/functions/v1/clipnburn-updates-v2', {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: '{"current":"0.0.1"}', signal: AbortSignal.timeout(15000)});
  if (!answer.ok) throw new Error('update service');
  const {manifest: m, signature, download_url: url} = await answer.json();
  if (!/^\d{1,4}\.\d{1,4}\.\d{1,4}$/.test(m?.version) || m.filename !== `ClipNBurn-${m.version}-Beta-Setup.exe` || !Number.isInteger(m.size) || !/^[a-f0-9]{64}$/.test(m.sha256)) throw new Error('release');
  const key = await crypto.subtle.importKey('jwk', {kty: 'RSA', n: base64url(bytes(PUBLIC_N)), e: 'AQAB', alg: 'RS256'}, {name: 'RSASSA-PKCS1-v1_5', hash: 'SHA-256'}, false, ['verify']);
  const text = JSON.stringify(Object.fromEntries(Object.keys(m).sort().map(k => [k, m[k]])));
  if (!await crypto.subtle.verify('RSASSA-PKCS1-v1_5', key, Uint8Array.from(atob(signature), c => c.charCodeAt(0)), new TextEncoder().encode(text))) throw new Error('signature');
  if (!url.startsWith(HOST + '/storage/v1/object/sign/clipnburn-private-updates/')) throw new Error('address');
  const file = await fetch(url, {headers: {Range: 'bytes=0-1'}, signal: AbortSignal.timeout(15000)});
  const total = Number(file.headers.get('content-range')?.split('/')[1]);
  const start = new Uint8Array(await file.arrayBuffer());
  if (file.status !== 206 || total !== m.size || start[0] !== 0x4d || start[1] !== 0x5a) throw new Error('installer');
  return {manifest: m, url};
}

// Search engines, link previews and browser prefetches are not downloads.
const ROBOT = /bot|crawl|spider|slurp|preview|facebookexternalhit|whatsapp|curl|wget|python|headless|monitor|uptime/i;
const isPerson = (req: Request) => req.method === 'GET' && !ROBOT.test(req.headers.get('user-agent') ?? 'bot') &&
  !/prefetch|prerender/i.test((req.headers.get('sec-purpose') ?? '') + (req.headers.get('purpose') ?? ''));

// A failed count must never stop or slow a download.
async function count(version: string) {
  try {
    const key = Deno.env.get('SUPABASE_SERVICE_ROLE_KEY')!;
    const saved = await fetch(HOST + '/rest/v1/site_downloads', {
      method: 'POST', headers: {apikey: key, Authorization: `Bearer ${key}`, 'Content-Type': 'application/json', Prefer: 'return=minimal'},
      body: JSON.stringify({version}), signal: AbortSignal.timeout(8000)});
    if (!saved.ok) console.error('download not counted', saved.status);
  } catch (problem) { console.error('download not counted', String(problem)); }
}

Deno.serve(async (req: Request) => {
  if (req.method === 'OPTIONS') return new Response(null, {status: 204, headers: CORS});
  if (req.method !== 'GET') return Response.json({error: 'method_not_allowed'}, {status: 405, headers: CORS});
  const wantsFile = new URL(req.url).searchParams.has('file');
  try {
    const {manifest: m, url} = await published();
    // @ts-ignore EdgeRuntime exists on Supabase; it finishes the count after the answer is sent.
    if (wantsFile && isPerson(req)) EdgeRuntime.waitUntil(count(m.version));
    if (wantsFile) return new Response(null, {status: 302, headers: {...CORS, Location: url + '&download=' + encodeURIComponent(m.filename)}});
    return Response.json({version: m.version, filename: m.filename, size: m.size, sha256: m.sha256}, {headers: CORS});
  } catch {
    if (wantsFile) return new Response(null, {status: 302, headers: {...CORS, Location: 'https://clipnburn.onrender.com/#download'}});
    return Response.json({error: 'unavailable'}, {status: 503, headers: CORS});
  }
});
