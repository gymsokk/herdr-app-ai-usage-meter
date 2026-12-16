import { View, div } from 'gpui-kit';
import { h_flex, v_flex } from 'gpui-base';
import { exec, theme, checking, appHome } from 'herdr';

function compact(n) {
  return n >= 1e6 ? (n/1e6).toFixed(2)+'M' : n >= 1000 ? (n/1000).toFixed(1)+'k' : String(n);
}
function reset(epoch) {
  const m = Math.max(0, Math.ceil((epoch*1000-Date.now())/60000));
  return m < 60 ? m+'m' : m < 1440 ? Math.floor(m/60)+'h '+m%60+'m' : Math.floor(m/1440)+'d '+Math.floor(m%1440/60)+'h';
}
export default class UsageMeters extends View {
  init(_props, cx) {
    if (checking()) return;
    const refresh = cx => cx.spawn(async cx => { await this.load(cx); });
    refresh(cx);
    cx.timer.every(120000, refresh);
  }
  async load(cx) {
    if (this.busy) return;
    this.busy = true;
    cx.notify();
    try {
      const r = await exec('python3', ['-I', appHome()+'/mods/usage-meters/report.py'], {timeout:16000});
      this.data = JSON.parse(r.stdout);
      this.time = new Date().toTimeString().slice(0,5);
      this.failed = false;
    } catch (_) { this.failed = true; }
    finally { this.busy = false; cx.notify(); }
  }
  render() {
    const t = theme(), d = this.data || {};
    const body = v_flex().id('usage-refresh').w_full().flex_none().px(14).py(8).cursor_pointer()
      .on_click((_e,cx) => cx.spawn(async cx => { await this.load(cx); }));
    const text = (s,c) => div().flex_none().text_size(11).text_color(c).child(s);
    function row(label, value, tip, pct, warn=false, heading=false) {
      const line = h_flex().w_full().h(20).flex_none().items_center().gap(8);
      const left = text(label, heading ? t.foreground : t.muted);
      line.child(heading ? left.font_semibold() : left);
      const middle = div().flex_1();
      if (Number.isFinite(pct)) middle.h(5).bg(t.raised).rounded(3).overflow_hidden()
        .child(div().h(5).rounded(3).bg(warn ? t.blocked : t.accent).w(Math.max(0,Math.min(100,pct))+'%'));
      body.child(line.child(middle).child(text(value, warn ? t.blocked : value==='—' ? t.dim : heading && label!=='OpenRouter' ? t.muted : t.foreground)).tooltip(tip));
    }
    row('OpenAI · used',this.busy ? 'Checking…' : this.failed ? 'Stale · retry' : this.time || 'Refresh', 'Codex plan · Click anywhere to refresh · Every 2 minutes',null,this.failed,true);
    for (const [key,label] of [['18000','5 hours'],['604800','Weekly']]) {
      const w = d.openai?.[key];
      row(label,w ? `${w[0]}% · ${reset(w[1])}` : '—',w ? `Resets ${new Date(w[1]*1000).toString()}` : 'Codex usage unavailable. Check your Codex login.',w?.[0],w?.[0]>=80);
    }
    row('OpenRouter',d.credits == null ? '—' : `$${d.credits.toFixed(2)} left`,'Account balance · total credits minus total usage',null,d.credits<=0 && d.credits!=null,true);
    const f=d.free;
    row('Free calls',f ? `${f[0]} / ${f[1]} left` : '—','Daily calls remaining · reported by OpenRouter',f?.[1] ? 100*f[0]/f[1] : null,f && f[0]<=f[1]*0.1);
    row('Pi activity · 24h',!d.local ? 'Unavailable' : !d.remoteEnabled ? 'Local' : d.remote ? 'Both hosts' : 'Partial','Saved Pi replies only. No account-wide quota reported for these providers.',null,false,true);
    for (const name of ['Freeflow','NVIDIA','Ollama']) {
      const sources=[d.local?.[name],d.remote?.[name]].filter(Boolean);
      const sum = key => sources.reduce((n,s)=>n+s[key],0);
      const rejected=sources.find(s=>s.rejected)?.rejected;
      const limited=!!rejected || sum('limited')>0;
      const note = rejected ? `Last observed HTTP 429: ${rejected}` : `Rate-limit errors: ${sum('limited')}`;
      const detail = name==='Ollama' ? ` · Loaded models: ${sources.map(s=>s.loaded ?? '?').join(' + ')}` : '';
      row(name+(name==='Ollama' && d.plan ? ' · '+d.plan : ''),sources.length ? `${sum('calls')} replies · ${limited ? (rejected ? '429 seen' : 'limit hit') : compact(sum('tokens'))+' tok'}` : '—',`${note}\n${sum('tokens')} tokens${detail}\nNo remaining quota reported. Counts exclude unsaved requests.`,null,limited);
    }
    const s=(d.remoteEnabled ? d.remote : d.local)?.Strata;
    row(d.remoteEnabled ? 'Strata · remote' : 'Strata · local',!s ? 'Unavailable' : s.online ? 'Online' : 'Not detected',s?.model || 'Configured Strata endpoint',null,false,true);
    row('Usage · 7d',s ? `${s.calls} replies · ${compact(s.tokens)} tok` : '—','Saved Pi replies over 7 days · input, output and cached tokens');
    const pct=s?.cap ? 100*s.context/s.cap : null;
    row('Last context',pct!=null ? `${Math.round(pct)}%` : '—',s?.last ? `${s.context} / ${s.cap} tokens · ${new Date(s.last*1000).toString()}` : 'No Strata usage in the past week',pct,pct>=90);
    return v_flex().id('usage-panel').size_full().min_h(0).bg(t.chrome).border_t(1).border_color(t.border).overflow_y_scrollbar().child(body);
  }
}
