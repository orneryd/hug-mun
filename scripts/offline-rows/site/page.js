const el = id => document.getElementById(id);
traces.ranked.forEach((d,i) => {
  if (i%4===0) el('question').add(new Option(d.question, i));
});
function render() {
  const d=traces[el('order').value][Number(el('question').value)+Number(el('arm').value)];
  const m=d.meta;
  el('token').textContent=m.reference||'–';
  el('decision').textContent=m.reference?'Model selected '+m.reference+' from '+m.candidates+' candidates':'Stopped before inference';
  const reasons={
    'unresolved':'No exact match for the requested identity and action.',
    'unconfirmed':'The camera sale was planned. Completion is unverified.',
    'ambiguous':'More than one event or identity fits the question.',
    'unsupported':'This request is outside the four read-only question forms.',
    'model disagreement':'The letter points to an event that fails the question check.'
  };
  el('why').textContent=d.rows.length?'Reference '+m.selected+' passed verification. The graph supplied '+d.rows.length+(d.rows.length===1?' row.':' rows.'):'No rows. '+reasons[m.decision];
  const t=el('rows');
  t.replaceChildren();
  if(d.rows.length) {
    for(const [i,row] of [d.columns,...d.rows].entries()){
      const tr=t.insertRow();
      row.forEach(value=>{
        const c=document.createElement(i?'td':'th');
        c.textContent=value;
        tr.append(c);
      });
    }
  }
  el('raw').textContent=JSON.stringify(d,null,2);
}
['question','arm','order'].forEach(id=>el(id).addEventListener('change',render));
function chart(pairs){
  el('ends').setAttribute('aria-pressed',!pairs);
  el('pairs').setAttribute('aria-pressed',pairs);
  const n=pairs?195:390;
  el('bars').replaceChildren();
  for(const [name,a,b] of [['Graph ranker',118,29],['Qwen 1.5B',107,22],['370M on Metal',83,10]]){
    const v=pairs?b:a;
    const line=document.createElement('div');
    line.className='bar';
    line.innerHTML='<span>'+name+'</span><div class="track"><div class="fill" style="width:'+100*v/n+'%"></div></div><strong>'+v+' / '+n+'</strong>';
    el('bars').append(line);
  }
}
el('ends').onclick=()=>chart(false);
el('pairs').onclick=()=>chart(true);
render(); chart(false);
