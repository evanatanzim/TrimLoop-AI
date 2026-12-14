const base = window.location.origin;
let token = '';
let user = null;
let history = [];
let editing = null;
const $ = id => document.getElementById(id);

function status(message, error = false) {
  $('status').textContent = message;
  $('status').classList.toggle('error', error);
}
function logout() {
  token = '';
  user = null;
  history = [];
  clearForm();
  $('messages').replaceChildren();
  $('materials').replaceChildren();
  $('login').reset();
  $('register').reset();
  $('workspace').hidden = true;
  $('auth').hidden = false;
  $('admin').hidden = true;
  $('account').textContent = 'Not signed in';
  $('profile-name').textContent = '';
  $('profile-email').textContent = '';
  $('profile-role').textContent = '';
}
async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (token) headers.set('Authorization', 'Bearer ' + token);
  if (options.body && !(options.body instanceof URLSearchParams)) {
    headers.set('Content-Type', 'application/json');
    options.body = JSON.stringify(options.body);
  }
  const response = await fetch(base + '/api/v1' + path, {...options, headers});
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token) logout();
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map(issue => issue.loc.join(' > ') + ': ' + issue.msg).join('\n')
      : detail;
    throw new Error(message || 'Request failed (' + response.status + ')');
  }
  return data;
}
function handle(form, action) {
  $(form).addEventListener('submit', async event => {
    event.preventDefault();
    const button = event.currentTarget.querySelector('button[type=submit], button:not([type])');
    const values = Object.fromEntries(new FormData(event.currentTarget));
    if (button) button.disabled = true;
    status('');
    try { await action(values); }
    catch (error) { status(error.message, true); }
    finally { if (button) button.disabled = false; }
  });
}
handle('register', async data => {
  await api('/auth/register', {method: 'POST', body: data});
  $('register').reset();
  status('Account created. You can now log in.');
});
handle('login', async data => {
  const result = await api('/auth/login', {method: 'POST', body: new URLSearchParams({username: data.email, password: data.password})});
  if (!result?.access_token) throw new Error('No access token returned.');
  token = result.access_token;
  try { user = await api('/auth/me'); } catch (error) { logout(); throw error; }
  $('login').reset();
  $('account').textContent = user.full_name || user.email;
  $('profile-name').textContent = 'Name: ' + (user.full_name || '');
  $('profile-email').textContent = 'Email: ' + user.email;
  $('profile-role').textContent = 'Role: ' + user.role;
  $('auth').hidden = true;
  $('workspace').hidden = false;
  $('admin').hidden = user.role !== 'admin';
  showPage('inventory');
  await loadMaterials();
  status('Logged in.');
});
function showPage(name) {
  document.querySelectorAll('.page').forEach(page => page.hidden = page.id !== name);
}
document.querySelectorAll('[data-page]').forEach(button => button.addEventListener('click', () => showPage(button.dataset.page)));
$('logout').addEventListener('click', () => { logout(); status('Logged out.'); });
function cell(row, value) {
  const td = row.insertCell();
  td.textContent = value ?? '';
  return td;
}
function formatNumber(value) {
  const text = String(value);
  return /^-?\d+\.\d+$/.test(text) ? text.replace(/0+$/, '').replace(/\.$/, '') : text;
}
async function loadMaterials(filters = Object.fromEntries(new FormData($('search')))) {
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value) query.set(key, value);
  const result = await api('/materials' + (query.size ? '?' + query : ''));
  const items = result;
  if (!Array.isArray(items)) throw new Error('Could not load materials.');
  $('materials').replaceChildren();
  $('inventory-note').textContent = items.length + ' material records shown';
  for (const item of items) {
    const row = $('materials').insertRow();
    for (const value of [item.material_code, item.name, item.specification, formatNumber(item.quantity) + ' ' + item.unit, formatNumber(item.unit_cost), item.quality_status, item.restriction]) cell(row, value);
    const actions = cell(row, '');
    if (user?.role === 'admin') {
      const edit = document.createElement('button'); edit.textContent = 'Edit';
      edit.addEventListener('click', async () => { try { const record = await api('/materials/' + encodeURIComponent(item.id)); editMaterial(record); } catch (error) { status(error.message, true); } });
      const remove = document.createElement('button'); remove.textContent = 'Delete'; remove.className = 'secondary';
      remove.addEventListener('click', async () => {
        if (!confirm('Delete ' + item.name + '?')) return;
        try { await api('/materials/' + encodeURIComponent(item.id), {method: 'DELETE'}); await loadMaterials(); status('Material deleted.'); } catch (error) { status(error.message, true); }
      });
      actions.append(edit, remove);
    } else actions.textContent = 'Read only';
  }
}
handle('search', loadMaterials);
function editMaterial(item) {
  editing = item.id;
  for (const field of $('material-form').elements) if (field.name && item[field.name] != null) field.value = item[field.name];
  $('form-title').textContent = 'Edit material';
  $('material-form').scrollIntoView({block: 'nearest'});
}
function clearForm() { editing = null; $('material-form').reset(); $('form-title').textContent = 'Add material'; }
$('cancel-edit').addEventListener('click', clearForm);
handle('material-form', async data => {
  if (user?.role !== 'admin') throw new Error('Admin only.');
  await api('/materials' + (editing ? '/' + encodeURIComponent(editing) : ''), {method: editing ? 'PATCH' : 'POST', body: data});
  clearForm();
  await loadMaterials();
  status('Material saved.');
});
function plainReply(content) {
  // Display text only: model output must never become HTML.
  return content
    .replace(/^\s*```[^\n]*$/gm, '')
    .replace(/^ {0,3}#{1,6}\s+/gm, '')
    .replace(/^\s*([-*_])(?:\s*\1){2,}\s*$/gm, '')
    .replace(/\*\*([^*\n]+)\*\*/g, '$1')
    .replace(/__([^_\n]+)__/g, '$1')
    .replace(/(^|\s)\*([^*\n]+)\*(?=\s|[.,!?;:]|$)/g, '$1$2')
    .replace(/(^|\s)_([^_\n]+)_(?=\s|[.,!?;:]|$)/g, '$1$2')
    .replace(/`([^`\n]+)`/g, '$1')
    .replace(/\[([^\]\n]+)\]\(([^)\n]+)\)/g, '$1 ($2)')
    .replace(/^\s*[*+]\s+/gm, '- ')
    .replace(/^ {0,3}> ?/gm, '')
    .replace(/^\|[ :|-]+\|[ \t]*$/gm, '')
    .replace(/^\|(.+)\|[ \t]*$/gm, (_, row) => row.split('|').map(cell => cell.trim()).join('  '))
    .trim();
}
function addMessage(role, content) {
  const div = document.createElement('div');
  div.className = 'message ' + role;
  div.textContent = role === 'user' ? 'You: ' + content : 'TrimLoop: ' + plainReply(content);
  $('messages').append(div);
  $('messages').scrollTop = $('messages').scrollHeight;
}
let chatVersion = 0;
$('clear-chat').addEventListener('click', () => { chatVersion++; history = []; $('messages').replaceChildren(); });
handle('chat', async data => {
  const message = data.message.trim();
  if (!message) return;
  const version = chatVersion;
  const currentToken = token;
  const result = await api('/chat', {method: 'POST', body: {message, history: history.slice(-20)}});
  if (version !== chatVersion || currentToken !== token) return;
  const reply = result?.reply;
  if (typeof reply !== 'string' || !reply.trim()) throw new Error('No chat reply returned.');
  addMessage('user', message);
  addMessage('assistant', reply + (result.tool_calls?.length ? '\nTools: ' + result.tool_calls.join(', ') : ''));
  history.push({role: 'user', content: message}, {role: 'assistant', content: reply});
  history = history.slice(-20);
  $('chat').reset();
});
