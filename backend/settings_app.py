"""Full Minecraft AI account settings MCP App."""
from __future__ import annotations

from mcp.server.apps import ResourceCsp
from .connected_accounts_app import apps

RESOURCE_URI = "ui://minecraft-ai-connector/settings.html"
HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>Minecraft AI Settings</title>
<style>
:root{color-scheme:dark;--bg:#071a2b;--panel:#0b2134;--panel2:#102b42;--line:#24445c;--text:#e8f3fa;--muted:#9bb2c3;--blue:#00b7ff;--green:#00d6a5;--red:#ff8d80}
*{box-sizing:border-box}body{margin:0;padding:18px;background:transparent;color:var(--text);font:14px/1.5 system-ui,sans-serif}.shell{max-width:900px;margin:auto}
header{display:flex;align-items:center;gap:12px;margin-bottom:16px}.logo{width:46px;height:46px;border-radius:13px;background:#123b56;display:grid;place-items:center;font-size:24px}h1{font-size:19px;margin:0}h2{font-size:15px;margin:0 0 12px}h3{font-size:13px;margin:0 0 8px}.muted,.hint{color:var(--muted);font-size:12px}
select,input,textarea{width:100%;background:#061726;color:var(--text);border:1px solid #35536a;border-radius:9px;padding:10px;font:inherit}textarea{min-height:76px;resize:vertical}label{display:block;font-size:12px;color:#c5d8e5;margin:10px 0 5px}
button{border:1px solid var(--line);border-radius:9px;background:#103651;color:var(--text);font-weight:650;padding:9px 12px;font:inherit;cursor:pointer}button.primary{background:var(--blue);border-color:var(--blue);color:#001523}button:disabled{opacity:.45;cursor:not-allowed}
.tabs{display:flex;gap:7px;overflow:auto;padding:2px 0 12px}.tab{white-space:nowrap;background:transparent}.tab[aria-selected=true]{border-color:var(--green);color:var(--green);background:#0c302f}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:15px;margin:10px 0}.row{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #1b394f}.row:last-child{border:0}.grow{flex:1;min-width:0}.pill{font-size:10px;color:var(--green);border:1px solid #226a59;border-radius:99px;padding:3px 8px}.empty{padding:14px;text-align:center;color:var(--muted);border:1px dashed #34536a;border-radius:9px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:10px}.stat{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:12px}.stat b{display:block;font-size:18px}.actions{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}.notice{padding:10px 12px;border-radius:9px;background:#102b42;color:#c5d8e5;font-size:12px;margin:12px 0}.good{border:1px solid #226a59}.bad{border:1px solid #80544c;color:#ffb7a9}.hidden{display:none!important}.goal{padding:12px 0;border-bottom:1px solid #1b394f}.goal:last-child{border:0}.progress{height:6px;background:#18364d;border-radius:99px;overflow:hidden;margin:7px 0}.progress i{display:block;height:100%;background:var(--green)}.foot{font-size:11px;color:var(--muted);margin-top:14px}
@media(max-width:520px){body{padding:12px}.card{padding:12px}.tabs{margin-right:-4px}}
</style></head>
<body><main class="shell">
<header><div class="logo">⛏</div><div class="grow"><h1>Minecraft AI Settings</h1><div class="muted">Account · Memory · Personality · Goals · Privacy</div></div><span class="pill">MCP App</span></header>
<section class="card"><h2>Capability status</h2><div class="notice">OAuth/device-code account linking is not implemented. Accounts must be linked through the currently supported flow.</div><div class="notice">The permissions panel stores preferences; it does not claim to enforce per-action permission switches.</div><div class="notice">Export and permanent deletion controls are not available yet.</div></section>
<section class="card"><h2>Selected Minecraft AI Account</h2><label for="account">Linked player account</label><select id="account"><option value="">Loading accounts…</option></select><div id="accountMeta" class="hint">Account identity is based on Minecraft Player UUID.</div><div class="actions"><button id="reload" type="button">Refresh settings</button></div></section>
<nav class="tabs" role="tablist" aria-label="Settings sections">
<button class="tab" data-tab="overview" aria-selected="true">Overview</button><button class="tab" data-tab="accounts" aria-selected="false">Accounts</button><button class="tab" data-tab="memory" aria-selected="false">AI Memory</button><button class="tab" data-tab="personality" aria-selected="false">Personality</button><button class="tab" data-tab="goals" aria-selected="false">Goals</button><button class="tab" data-tab="permissions" aria-selected="false">Permissions</button><button class="tab" data-tab="privacy" aria-selected="false">Privacy</button>
</nav>
<div id="notice" class="notice hidden" role="status" aria-live="polite"></div>
<section id="panel-overview" class="panel">
<div class="grid"><div class="stat"><span class="muted">Account status</span><b id="ovAccount">—</b><span class="hint">UUID-linked identity</span></div><div class="stat"><span class="muted">Saved memories</span><b id="ovMemory">—</b><span class="hint">Inventory and game history</span></div><div class="stat"><span class="muted">Goals</span><b id="ovGoals">—</b><span class="hint">Persistent player plans</span></div></div>
<div class="card"><h2>Account summary</h2><div id="overviewSummary" class="empty">Select a linked Minecraft AI Account.</div></div>
<div class="card"><h2>Quick settings</h2><p class="muted">Manage communication style in Personality, saved player history in AI Memory, and plans in Goals.</p></div>
</section>
<section id="panel-accounts" class="panel hidden">
<div class="card"><h2>Connected Minecraft AI Accounts</h2><div id="accountList" class="empty">Loading…</div><p class="hint">This is your linked human Minecraft profile. The AI player identity below is separate.</p></div>
<div class="card"><h2>Separate AI Minecraft Player</h2><div id="aiIdentityStatus" class="empty">Select a linked account to check its AI player identity.</div><label for="aiPlayerName">AI Minecraft username</label><input id="aiPlayerName" maxlength="16" minlength="3" pattern="[A-Za-z0-9_]{3,16}" placeholder="Example: SJ_AI"><div class="actions"><button id="createAiIdentity" class="primary">Create AI player identity</button><button id="reloadAiIdentity" type="button">Refresh identity</button></div><p class="hint">The saved name and generated UUID persist in the backend across plugin uninstall/reinstall. This identity record does not create or authenticate a paid Minecraft Java account, and cannot join online-mode servers by itself.</p></div>
</section>
<section id="panel-memory" class="panel hidden">
<div class="card"><h2>AI Memory</h2><p class="muted">Read-only memory viewer for the selected UUID. Memory is stored by the plugin backend, not directly in ChatGPT private memory.</p><div id="memoryContent" class="empty">Select an account to load saved memory.</div></div>
</section>
<section id="panel-personality" class="panel hidden">
<div class="card"><h2>Personality & communication</h2><label for="personality">AI personality</label><select id="personality"><option value="friendly_companion">Friendly companion</option><option value="strategist">Strategist</option><option value="explorer">Explorer</option><option value="builder">Builder</option></select><label for="language">Response language</label><select id="language"><option value="auto">Automatic (match conversation)</option><option value="en">English</option><option value="ta">தமிழ்</option><option value="hi">हिन्दी</option></select><label for="style">Response detail</label><select id="style"><option value="detailed">Detailed</option><option value="concise">Concise</option></select><div class="actions"><button id="savePersonality" class="primary">Save personality</button></div></div>
</section>
<section id="panel-goals" class="panel hidden">
<div class="card"><h2>Player goals</h2><div id="goalList" class="empty">Select an account to load goals.</div></div>
<div class="card"><h2>Create a goal</h2><label for="world">World ID</label><input id="world" maxlength="256" value="unknown" placeholder="Current world identifier"><label for="goalTitle">Goal title</label><input id="goalTitle" maxlength="120" placeholder="e.g. Build a starter base"><label for="goalDescription">Description</label><textarea id="goalDescription" maxlength="2000" placeholder="Describe the objective (optional)"></textarea><div class="actions"><button id="createGoal" class="primary">Create goal</button></div><p class="hint">Goals save plans only; they do not authorize the AI to perform gameplay actions.</p></div>
</section>
<section id="panel-permissions" class="panel hidden">
<div class="card"><h2>Permission level</h2><p class="muted">Choose how ChatGPT should handle actions for this Minecraft AI account. These preferences are saved to the backend.</p>
<label for="permissionMode">Default permission</label><select id="permissionMode"><option value="always_ask">Always ask — no action is pre-approved</option><option value="read_only">Allow read actions — ask before changes</option><option value="low_risk" selected>Allow low-risk actions — recommended</option><option value="allow_all">Allow all actions — elevated risk</option></select>
<div class="notice">High-impact actions such as server joining, command execution, movement, and block interaction remain unavailable until their real execution tools are implemented. Saving a preference does not create those capabilities.</div></div>
<div class="card"><h2>Action permissions</h2>
<label class="row"><span class="grow"><b>Read Minecraft memory</b><span class="hint">Read saved game history and goals.</span></span><input type="checkbox" id="perm_read_memory"></label><label class="row"><span class="grow"><b>Read inventory</b><span class="hint">View inventory snapshots and item changes.</span></span><input type="checkbox" id="perm_read_inventory"></label><label class="row"><span class="grow"><b>Read server information</b><span class="hint">Check server status and metadata.</span></span><input type="checkbox" id="perm_read_server_info"></label><label class="row"><span class="grow"><b>Send chat messages</b><span class="hint">Send messages as the AI player (runtime not yet available).</span></span><input type="checkbox" id="perm_send_chat"></label><label class="row"><span class="grow"><b>Execute Minecraft commands</b><span class="hint">Run commands with the AI identity (runtime not yet available).</span></span><input type="checkbox" id="perm_execute_commands"></label><label class="row"><span class="grow"><b>Join multiplayer server</b><span class="hint">Connect the AI player to a server (bot runtime not yet available).</span></span><input type="checkbox" id="perm_join_server"></label><label class="row"><span class="grow"><b>Move AI player</b><span class="hint">Control movement in a world (runtime not yet available).</span></span><input type="checkbox" id="perm_move_player"></label><label class="row"><span class="grow"><b>Interact with blocks</b><span class="hint">Use or change blocks (runtime not yet available).</span></span><input type="checkbox" id="perm_interact_blocks"></label><label class="row"><span class="grow"><b>Manage AI account</b><span class="hint">Change or remove persistent AI account identity.</span></span><input type="checkbox" id="perm_manage_ai_account"></label>
<div class="actions"><button id="savePermissions" class="primary">Save permissions</button><button id="resetPermissions" type="button">Reset to recommended</button></div>
<p class="hint">The permission preferences are stored per linked player UUID. ChatGPT's platform-level plugin approval controls are managed by ChatGPT and cannot be changed by this app.</p></div>
</section>
<section id="panel-privacy" class="panel hidden">
<div class="card"><h2>Memory Sync Permissions</h2><p class="muted">These switches control what the plugin backend accepts and stores from the Fabric mod. All categories are OFF by default.</p>
<label class="row"><span class="grow"><b>Master Memory Sync</b><span class="hint">Allow new Minecraft snapshots to be stored.</span></span><input type="checkbox" id="privacy_memory"></label>
<label class="row"><span class="grow"><b>Inventory Sync</b><span class="hint">Store current inventory and item changes.</span></span><input type="checkbox" id="privacy_inventory"></label>
<label class="row"><span class="grow"><b>Coordinates Sync</b><span class="hint">Store player position coordinates.</span></span><input type="checkbox" id="privacy_coordinates"></label>
<label class="row"><span class="grow"><b>Game History Sync</b><span class="hint">Store health, hunger, experience, dimension and command tree.</span></span><input type="checkbox" id="privacy_history"></label>
<div class="actions"><button id="savePrivacy" class="primary">Save privacy settings</button></div>
<div class="notice">Master Sync OFF blocks all new snapshots at the backend. Turning a switch OFF does not erase previously stored memory.</div></div>
<div class="card"><h2>Privacy & data</h2><div class="row"><div class="grow"><b>Account identity</b><div class="hint">Minecraft Player UUID; ChatGPT display name is not used.</div></div></div><div class="row"><div class="grow"><b>Credential handling</b><div class="hint">This settings screen never asks for Microsoft passwords, access tokens, or session secrets.</div></div></div><div class="row"><div class="grow"><b>Stored data</b><div class="hint">Only categories enabled above are accepted for new snapshots. Previously stored data remains until a supported deletion process is provided.</div></div></div></div>
</section>
<p class="foot">Minecraft AI Account is separate from Microsoft sign-in. ChatGPT's native Connected Accounts settings are platform-owned; this is the plugin's own in-chat settings app.</p>
</main>
<script type="module">
import { App } from 'https://unpkg.com/@modelcontextprotocol/ext-apps@0.4.0/app-with-deps';
const app=new App({name:'Minecraft AI Settings',version:'1.0.0'}),$=id=>document.getElementById(id);
let accounts=[],selected=null,memory=null,goals=[];
function payload(r){if(r?.structuredContent)return r.structuredContent;const t=r?.content?.find(x=>x.type==='text')?.text;if(t){try{return JSON.parse(t)}catch{}}return {}}
function notify(s,bad=false){const n=$('notice');n.textContent=s;n.className='notice '+(bad?'bad':'good')}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function uuid(){return selected?.player_uuid||''}
function showTab(name){document.querySelectorAll('.tab').forEach(b=>b.setAttribute('aria-selected',String(b.dataset.tab===name)));document.querySelectorAll('.panel').forEach(p=>p.classList.toggle('hidden',p.id!=='panel-'+name));if(name==='memory')loadMemory();if(name==='personality')loadPersonality();if(name==='goals')loadGoals();if(name==='privacy')loadPrivacy()}
async function call(name,args={}){return payload(await app.callServerTool({name,arguments:args}))}
function renderAccounts(){const sel=$('account'),list=$('accountList');sel.replaceChildren(new Option(accounts.length?'Choose an account':'No linked accounts',''));for(const a of accounts){const o=new Option(a.account_name+' · '+a.player_name,a.player_uuid);sel.add(o)}if(selected)sel.value=selected.player_uuid;if(!accounts.length){list.className='empty';list.textContent='No linked Minecraft AI Accounts yet.';return}list.className='';list.replaceChildren(...accounts.map(a=>{const d=document.createElement('div');d.className='row';const x=document.createElement('div');x.className='grow';const b=document.createElement('b');b.textContent=a.account_name;const p=document.createElement('div');p.className='hint';p.textContent=a.player_name+' · '+a.player_uuid;x.append(b,p);const badge=document.createElement('span');badge.className='pill';badge.textContent='Linked';d.append(x,badge);return d}))}
async function loadAll(){ $('reload').disabled=true;try{const r=await call('settings_list_accounts');accounts=Array.isArray(r.accounts)?r.accounts:[];if(!selected||!accounts.some(a=>a.player_uuid===selected.player_uuid))selected=accounts[0]||null;renderAccounts();$('account').value=uuid();$('ovAccount').textContent=selected?'Linked':'Not linked';$('accountMeta').textContent=selected?selected.player_name+' · '+selected.player_uuid:'Link a Minecraft player to get started.';if(selected){await Promise.all([loadMemory(),loadGoals(),loadPersonality(),loadPermissions(),loadPrivacy(),loadAiIdentity()])}else{$('overviewSummary').textContent='No account linked yet. Open Connected Accounts to link an active Minecraft player.';$('ovMemory').textContent='0';$('ovGoals').textContent='0'}notify('Settings refreshed.')}catch(e){notify('Could not load settings: '+(e?.message||e),true)}finally{$('reload').disabled=false}}
async function loadMemory(){if(!selected){$('memoryContent').textContent='Select an account first.';return}try{memory=await call('settings_get_memory',{player_uuid:uuid(),limit:50});if(!memory.found){$('memoryContent').textContent='No linked memory found for this account.';return}const inv=Object.values(memory.current_inventory_by_world||{});const hist=memory.inventory_history||[],events=memory.game_history||[];$('ovMemory').textContent=String(inv.length+hist.length+events.length);$('memoryContent').innerHTML='<div class="grid"><div class="stat"><span class="muted">World snapshots</span><b>'+inv.length+'</b></div><div class="stat"><span class="muted">Item changes</span><b>'+hist.length+'</b></div><div class="stat"><span class="muted">Game events</span><b>'+events.length+'</b></div></div><h3 style="margin-top:14px">Latest inventory by world</h3>'+(inv.length?inv.map(v=>'<div class="row"><div class="grow"><b>'+esc(v.world_id)+'</b><div class="hint">'+esc(v.captured_at)+'</div></div><span class="pill">'+Object.keys(v.items||{}).length+' item types</span></div>').join(''):'<div class="empty">No inventory snapshots recorded yet.</div>')+'<h3 style="margin-top:14px">Recent item history</h3>'+(hist.length?hist.slice(0,12).map(v=>'<div class="row"><div class="grow">'+esc(v.item_id)+'<div class="hint">'+esc(v.event_type)+' · '+esc(v.recorded_at)+'</div></div><b>'+(v.delta>0?'+':'')+v.delta+'</b></div>').join(''):'<div class="empty">No item changes recorded.</div>');$('overviewSummary').textContent=selected.account_name+' is linked to '+selected.player_name+'. Memory is stored by UUID.'}catch(e){$('memoryContent').textContent='Memory could not be loaded: '+e}}
async function loadPersonality(){if(!selected)return;try{const p=await call('settings_get_personality',{player_uuid:uuid()});if(p.found){$('personality').value=p.personality||'friendly_companion';$('language').value=p.language||'auto';$('style').value=p.response_style||'detailed'}}catch(e){notify('Could not load personality: '+e,true)}}
async function loadPermissions(){if(!selected)return;try{const p=await call('settings_get_permissions',{player_uuid:uuid()});$('permissionMode').value=p.permission_mode||'low_risk';const values=p.permissions||{};for(const id of ['read_memory','read_inventory','read_server_info','send_chat','execute_commands','join_server','move_player','interact_blocks','manage_ai_account'])$('perm_'+id).checked=Boolean(values[id])}catch(e){notify('Could not load permissions: '+e,true)}} 
async function loadPrivacy(){if(!selected)return;try{const p=await call("settings_get_privacy",{player_uuid:uuid()});$("privacy_memory").checked=Boolean(p.memory_sync);$("privacy_inventory").checked=Boolean(p.inventory_sync);$("privacy_coordinates").checked=Boolean(p.coordinates_sync);$("privacy_history").checked=Boolean(p.game_history_sync);for(const id of ["privacy_inventory","privacy_coordinates","privacy_history"])$(id).disabled=!p.memory_sync}catch(e){notify("Could not load privacy settings: "+e,true)}}
async function loadAiIdentity(){if(!selected){$('aiIdentityStatus').textContent='Select a linked human Minecraft account first.';return}try{const r=await call('get_ai_minecraft_player_identity',{owner_player_uuid:uuid()});if(r.found&&r.identity){$('aiIdentityStatus').innerHTML='<b>'+esc(r.identity.ai_player_name)+'</b><div class="hint">AI Player UUID: '+esc(r.identity.ai_player_uuid)+'</div><span class="pill">Saved identity</span>';$('aiPlayerName').value=r.identity.ai_player_name;$('createAiIdentity').disabled=true;$('createAiIdentity').textContent='Identity already created'}else{$('aiIdentityStatus').textContent='No separate AI player identity exists yet.';$('createAiIdentity').disabled=false;$('createAiIdentity').textContent='Create AI player identity'}}catch(e){$('aiIdentityStatus').textContent='Could not load AI identity: '+e}}
$('createAiIdentity').addEventListener('click',async()=>{if(!selected)return notify('Select a linked account first.',true);const name=$('aiPlayerName').value.trim();if(!/^[A-Za-z0-9_]{3,16}$/.test(name))return notify('Use 3–16 letters, numbers, or underscores.',true);if(!confirm('Create a separate persistent AI Minecraft identity named '+name+'?'))return;$('createAiIdentity').disabled=true;try{const r=await call('create_ai_minecraft_player_identity',{owner_player_uuid:uuid(),ai_player_name:name,confirmed:true});if(r.created||r.status==='existing'){notify('AI player identity saved.');await loadAiIdentity()}else notify('Identity not created: '+(r.status||'unknown'),true)}catch(e){notify('AI identity creation failed: '+e,true)}finally{$('createAiIdentity').disabled=false}});
$('reloadAiIdentity').addEventListener('click',loadAiIdentity);

$('savePermissions').addEventListener('click',async()=>{if(!selected)return notify('Select an account first.',true);const ids=['read_memory','read_inventory','read_server_info','send_chat','execute_commands','join_server','move_player','interact_blocks','manage_ai_account'];const permissions=Object.fromEntries(ids.map(id=>[id,$('perm_'+id).checked]));$('savePermissions').disabled=true;try{const r=await call('settings_set_permissions',{player_uuid:uuid(),permission_mode:$('permissionMode').value,permissions});notify(r.saved?'Permission preferences saved.':'Could not save permissions.',!r.saved);if(r.saved)await loadPermissions()}catch(e){notify('Permission save failed: '+e,true)}finally{$('savePermissions').disabled=false}});
$('resetPermissions').addEventListener('click',()=>{$('permissionMode').value='low_risk';for(const id of ['read_memory','read_inventory','read_server_info','send_chat','execute_commands','join_server','move_player','interact_blocks','manage_ai_account'])$('perm_'+id).checked=['read_memory','read_inventory','read_server_info','send_chat'].includes(id)});

async function loadGoals(){if(!selected)return;try{const r=await call('settings_get_goals',{player_uuid:uuid(),limit:50});goals=r.goals||[];$('ovGoals').textContent=String(goals.length);const root=$('goalList');if(!goals.length){root.className='empty';root.textContent='No goals saved for this player.';return}root.className='';root.innerHTML=goals.map(g=>'<div class="goal"><div class="row"><div class="grow"><b>'+esc(g.title)+'</b><div class="hint">'+esc(g.world_id)+' · '+esc(g.status)+'</div></div><span class="pill">'+g.progress+'%</span></div><div class="progress"><i style="width:'+Math.max(0,Math.min(100,g.progress))+'%"></i></div><div class="hint">'+esc(g.description)+'</div><label>Update status</label><div class="actions"><button data-goal="'+esc(g.goal_id)+'" data-status="active">Active</button><button data-goal="'+esc(g.goal_id)+'" data-status="paused">Pause</button><button data-goal="'+esc(g.goal_id)+'" data-status="completed">Complete</button></div></div>').join('');root.querySelectorAll('button[data-goal]').forEach(b=>b.addEventListener('click',async()=>{b.disabled=true;try{const u=await call('settings_update_goal',{player_uuid:uuid(),goal_id:b.dataset.goal,status:b.dataset.status});if(u.updated){notify('Goal updated.');await loadGoals()}else notify('Goal update failed.',true)}catch(e){notify('Goal update failed: '+e,true)}finally{b.disabled=false}}))}catch(e){$('goalList').textContent='Goals could not be loaded: '+e}}
$('account').addEventListener('change',async()=>{selected=accounts.find(a=>a.player_uuid===$('account').value)||null;$('accountMeta').textContent=selected?selected.player_name+' · '+selected.player_uuid:'Select an account';await loadAll()});
$('reload').addEventListener('click',loadAll);document.querySelectorAll('.tab').forEach(b=>b.addEventListener('click',()=>showTab(b.dataset.tab)));
$('savePersonality').addEventListener('click',async()=>{if(!selected)return notify('Select an account first.',true);$('savePersonality').disabled=true;try{const r=await call('settings_set_personality',{player_uuid:uuid(),personality:$('personality').value,language:$('language').value,response_style:$('style').value});notify(r.saved?'Personality settings saved.':'Could not save personality.',!r.saved)}catch(e){notify('Save failed: '+e,true)}finally{$('savePersonality').disabled=false}});
$('createGoal').addEventListener('click',async()=>{if(!selected)return notify('Select an account first.',true);const title=$('goalTitle').value.trim();if(!title)return notify('Enter a goal title.',true);$('createGoal').disabled=true;try{const r=await call('settings_create_goal',{player_uuid:uuid(),world_id:$('world').value.trim()||'unknown',title,description:$('goalDescription').value.trim()});if(r.created){$('goalTitle').value='';$('goalDescription').value='';notify('Goal created.');await loadGoals()}else notify('Goal was not created: '+(r.status||'unknown'),true)}catch(e){notify('Create goal failed: '+e,true)}finally{$('createGoal').disabled=false}});
app.ontoolresult=()=>loadAll();await app.connect();await loadAll();
</script></body></html>"""

apps.add_html_resource(
    RESOURCE_URI, HTML,
    name="minecraft-ai-settings",
    title="Minecraft AI Settings",
    description="Manage Minecraft AI account preferences, memory, personality, and goals.",
    csp=ResourceCsp(resource_domains=["https://unpkg.com"]),
    prefers_border=True,
)

@apps.tool(resource_uri=RESOURCE_URI, visibility=["model"], title="Open Minecraft AI Settings")
async def open_minecraft_ai_settings() -> dict[str, object]:
    """Open the complete in-chat Minecraft AI settings panel."""
    return {
        "message": "Minecraft AI Settings is open. Choose a linked player account to manage memory, personality, and goals. Account linking remains in the Connected Accounts panel.",
        "sections": ["overview", "accounts", "memory", "personality", "goals", "permissions", "privacy"],
    }

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="List Minecraft AI settings accounts")
async def settings_list_accounts() -> dict[str, object]:
    """List linked Minecraft AI accounts for the settings UI."""
    from . import memory_store
    return memory_store.get_linked_accounts()

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Read Minecraft AI account memory")
async def settings_get_memory(player_uuid: str, limit: int = 50) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.get_memory(player_uuid, limit)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Read Minecraft AI personality")
async def settings_get_personality(player_uuid: str) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.get_player_personality(player_uuid)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Save Minecraft AI personality")
async def settings_set_personality(player_uuid: str, personality: str = "friendly_companion", language: str = "auto", response_style: str = "detailed") -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.set_player_personality(player_uuid, personality, language, response_style)
    except (ValueError, TypeError) as exc:
        return {"saved": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Read Minecraft AI goals")
async def settings_get_goals(player_uuid: str, world_id: str | None = None, limit: int = 50) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.get_goals(player_uuid, world_id, limit)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "goals": [], "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Create Minecraft AI goal")
async def settings_create_goal(player_uuid: str, world_id: str, title: str, description: str = "") -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.create_goal(player_uuid, world_id, title, description)
    except (ValueError, TypeError) as exc:
        return {"created": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Update Minecraft AI goal")
async def settings_update_goal(player_uuid: str, goal_id: str, status: str | None = None, progress: int | None = None, description: str | None = None) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.update_goal(player_uuid, goal_id, status, progress, description)
    except (ValueError, TypeError) as exc:
        return {"updated": False, "status": "invalid_request", "error": str(exc)}

 
@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Read Minecraft AI permissions")
async def settings_get_permissions(player_uuid: str) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.get_player_permissions(player_uuid)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Save Minecraft AI permissions")
async def settings_set_permissions(player_uuid: str, permission_mode: str, permissions: dict[str, bool]) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.set_player_permissions(player_uuid, permission_mode, permissions)
    except (ValueError, TypeError) as exc:
        return {"saved": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Read Minecraft AI privacy settings")
async def settings_get_privacy(player_uuid: str) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.get_player_privacy_settings(player_uuid)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Save Minecraft AI privacy settings")
async def settings_set_privacy(player_uuid: str, settings: dict[str, bool]) -> dict[str, object]:
    from . import memory_store
    try:
        return memory_store.set_player_privacy_settings(player_uuid, settings)
    except (ValueError, TypeError) as exc:
        return {"saved": False, "status": "invalid_request", "error": str(exc)}
