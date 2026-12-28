"""Interactive Connected Accounts MCP App for ChatGPT."""
from __future__ import annotations
from mcp.server.apps import Apps, ResourceCsp
from . import memory_store

RESOURCE_URI = "ui://minecraft-ai-connector/connected-accounts.html"
HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>Minecraft AI Connected Accounts</title>
<style>
:root{color-scheme:dark;--panel:#0b2134;--line:#24445c;--text:#e8f3fa;--muted:#9bb2c3;--blue:#00b7ff;--green:#00d6a5}*{box-sizing:border-box}body{margin:0;padding:18px;background:transparent;color:var(--text);font:14px/1.5 system-ui,sans-serif}.shell{max-width:760px;margin:auto}header{display:flex;align-items:center;gap:12px;margin-bottom:16px}.logo{width:44px;height:44px;border-radius:12px;background:#123b56;display:grid;place-items:center;font-size:23px}h1{font-size:18px;margin:0}.muted{color:var(--muted);font-size:12px}.card{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:15px;margin:12px 0}.card h2{font-size:14px;margin:0 0 10px}.row{display:flex;align-items:center;gap:10px;padding:10px 0;border-bottom:1px solid #1b394f}.row:last-child{border:0}.avatar{width:34px;height:34px;border-radius:9px;background:#173b55;display:grid;place-items:center;color:var(--blue);font-weight:700}.grow{flex:1;min-width:0}.uuid{font-size:11px;color:var(--muted);overflow-wrap:anywhere}.pill{font-size:10px;color:var(--green);border:1px solid #226a59;border-radius:99px;padding:3px 8px}.empty{padding:15px;text-align:center;color:var(--muted);border:1px dashed #34536a;border-radius:9px}label{display:block;font-size:12px;margin:12px 0 6px;color:#c5d8e5}select,input[type=text]{width:100%;background:#061726;color:var(--text);border:1px solid #35536a;border-radius:9px;padding:11px;font:inherit}.confirm{display:flex;gap:9px;align-items:flex-start;font-size:12px;color:#c5d8e5;margin:13px 0}.confirm input{margin-top:3px;accent-color:var(--green)}button{border:0;border-radius:9px;background:var(--blue);color:#001523;font-weight:700;padding:11px 15px;font:inherit;cursor:pointer}button.secondary{background:transparent;color:var(--text);border:1px solid var(--line)}button:disabled{opacity:.4;cursor:not-allowed}.actions{display:flex;gap:8px;margin-top:12px;flex-wrap:wrap}.notice{padding:10px 12px;border-radius:9px;background:#102b42;color:#c5d8e5;font-size:12px;margin-top:12px}.good{border:1px solid #226a59}.bad{border:1px solid #80544c;color:#ffb7a9}.hidden{display:none}.foot{font-size:11px;color:var(--muted)}
</style></head><body><main class="shell"><header><div class="logo">⛏</div><div><h1>Minecraft AI Connector</h1><div class="muted">Connected Accounts · ChatGPT Plugin</div></div></header>
<section class="card"><h2>Linked Minecraft AI Accounts</h2><div id="accounts"><div class="empty">Loading linked accounts…</div></div></section>
<section class="card"><h2>Connect a Minecraft Player</h2><p class="muted">Select a player reported by the Fabric mod. The AI Account name must match the Minecraft player name. Linking requires your confirmation.</p><label for="profile">Minecraft player</label><select id="profile"><option value="">Loading active players…</option></select><label for="accountName">Minecraft AI Account name</label><input id="accountName" type="text" maxlength="32" autocomplete="off" placeholder="Enter the exact Minecraft player name"><label class="confirm"><input id="confirm" type="checkbox"><span>I confirm that I own or am authorized to link this Minecraft player profile to its persistent Minecraft AI Account.</span></label><div class="actions"><button id="link" disabled>Confirm &amp; Link Account</button><button id="refresh" class="secondary" type="button">Refresh</button></div><div id="message" class="notice hidden" role="status" aria-live="polite"></div></section>
<p class="foot">Identity uses the Minecraft Player UUID, never the ChatGPT display name. This screen does not request Microsoft passwords or session tokens.</p></main>
<script type="module">
import { App } from 'https://unpkg.com/@modelcontextprotocol/ext-apps@0.4.0/app-with-deps';
const app=new App({name:'Minecraft AI Connected Accounts',version:'1.0.0'}),el=id=>document.getElementById(id);let profiles=[],accounts=[];
function data(r){if(r?.structuredContent)return r.structuredContent;const t=r?.content?.find(x=>x.type==='text')?.text;if(t){try{return JSON.parse(t)}catch{}}return {}}
function msg(t,k=''){const n=el('message');n.textContent=t;n.className='notice'+(k?' '+k:'')}
function linked(id){return accounts.some(a=>a.player_uuid===id)}
function drawAccounts(){const root=el('accounts');if(!accounts.length){root.innerHTML='<div class="empty">No Minecraft AI Accounts linked yet.</div>';return}root.replaceChildren(...accounts.map(a=>{const row=document.createElement('div');row.className='row';const av=document.createElement('div');av.className='avatar';av.textContent=(a.player_name||'?').slice(0,1).toUpperCase();const main=document.createElement('div');main.className='grow';const n=document.createElement('div');n.textContent=a.account_name;const u=document.createElement('div');u.className='uuid';u.textContent=a.player_name+' · '+a.player_uuid;main.append(n,u);const pill=document.createElement('span');pill.className='pill';pill.textContent='Linked';row.append(av,main,pill);return row}))}
function validate(){const p=profiles.find(x=>x.player_uuid===el('profile').value);el('link').disabled=!(p&&!linked(p.player_uuid)&&el('accountName').value.trim().toLowerCase()===p.player_name.toLowerCase()&&el('confirm').checked)}
function drawProfiles(){const s=el('profile');s.replaceChildren(new Option('Choose an active Minecraft player',''));for(const p of profiles){const o=new Option(p.player_name+' · '+(linked(p.player_uuid)?'Already linked':'Available'),p.player_uuid);o.disabled=linked(p.player_uuid);s.add(o)}if(!profiles.length)s.replaceChildren(new Option('No active player found — enter a world with the Fabric mod',''));validate()}
async function refresh(){el('refresh').disabled=true;try{const [a,p]=await Promise.all([app.callServerTool({name:'connected_accounts_list',arguments:{}}),app.callServerTool({name:'connected_accounts_active_players',arguments:{}})]);const ad=data(a),pd=data(p);accounts=Array.isArray(ad.accounts)?ad.accounts:[];profiles=Array.isArray(pd.profiles)?pd.profiles:[];drawAccounts();drawProfiles();msg(profiles.length?'Account list refreshed.':'No active player yet. Launch Minecraft with the Fabric mod, enter a world, then refresh.',profiles.length?'good':'')}catch(e){msg('Could not load accounts: '+(e?.message||String(e)),'bad')}finally{el('refresh').disabled=false}}
el('profile').addEventListener('change',()=>{const p=profiles.find(x=>x.player_uuid===el('profile').value);if(p)el('accountName').value=p.player_name;validate()});el('accountName').addEventListener('input',validate);el('confirm').addEventListener('change',validate);el('refresh').addEventListener('click',refresh);
el('link').addEventListener('click',async()=>{const p=profiles.find(x=>x.player_uuid===el('profile').value);if(!p)return;el('link').disabled=true;msg('Linking Minecraft Player UUID…');try{const r=data(await app.callServerTool({name:'connected_accounts_link_player',arguments:{account_name:el('accountName').value.trim(),minecraft_player_name:p.player_name,player_uuid:p.player_uuid,confirmed:true}}));if(r.status==='created'||r.status==='existing'){msg(r.status==='created'?'Minecraft AI Account linked successfully.':'This player UUID is already linked.','good');el('confirm').checked=false;await refresh()}else msg(r.message||r.error||'Account linking was not completed.','bad')}catch(e){msg('Account linking failed: '+(e?.message||String(e)),'bad')}validate()});
app.ontoolresult=()=>refresh();await app.connect();await refresh();
</script></body></html>"""

apps = Apps()
apps.add_html_resource(
    RESOURCE_URI, HTML,
    name="minecraft-ai-connected-accounts",
    title="Minecraft AI Connected Accounts",
    description="View linked accounts and explicitly link an active Minecraft player.",
    csp=ResourceCsp(resource_domains=["https://unpkg.com"]),
    prefers_border=True,
)

@apps.tool(resource_uri=RESOURCE_URI, visibility=["model"], title="Open Minecraft AI Connected Accounts")
async def open_connected_accounts() -> dict[str, object]:
    """Open the interactive Connected Accounts settings panel."""
    data = memory_store.get_linked_accounts()
    return {"message": "Connected Accounts settings are ready. The panel lists linked profiles and provides explicit UUID-based linking.", "linked_accounts": data["count"], "accounts": data["accounts"]}

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="List linked Minecraft AI accounts")
async def connected_accounts_list() -> dict[str, object]:
    """Return linked accounts to the Connected Accounts UI."""
    return memory_store.get_linked_accounts()

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="List active Minecraft players")
async def connected_accounts_active_players() -> dict[str, object]:
    """Return recent Fabric-reported player profiles for account linking."""
    return memory_store.get_active_player_profiles()

@apps.tool(resource_uri=RESOURCE_URI, visibility=["app"], title="Link a Minecraft player account")
async def connected_accounts_link_player(account_name: str, minecraft_player_name: str, player_uuid: str, confirmed: bool = False) -> dict[str, object]:
    """Link a player UUID only after explicit user confirmation."""
    return memory_store.create_or_get_account(account_name, minecraft_player_name, player_uuid, confirmed)
