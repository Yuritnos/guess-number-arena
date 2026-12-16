const glyphs = {
 game:'<path d="M8 5h8c3 0 4 2.4 4.8 6.3l1 5c.6 3.7-2.1 4-4.2 2l-2.4-2.4H8.8l-2.4 2.4c-2.1 2-4.8 1.7-4.2-2l1-5C4 7.4 5 5 8 5Z"/><path d="M6.5 10.5h4m-2-2v4m7-1.2h.1m2-2.2h.1"/>',
 code:'<path d="m7 6-6 6 6 6m10-12 6 6-6 6m-3-15-4 18"/>',
 trophy:'<path d="M6 3h12v5c0 4-2.7 7-6 7s-6-3-6-7V3Zm6 12v4m-5 2h10M6 5H2v1c0 3.4 2 5 5 5m11-6h4v1c0 3.4-2 5-5 5"/>',
 book:'<path d="M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14"/>',
 mute:'<path d="M11 3 5 8H2v8h3l6 5zM16 9l6 6m0-6-6 6"/>',
 speaker:'<path d="M11 3 5 8H2v8h3l6 5zM15 8q4 4 0 8m3-11q7 7 0 14"/>',
 rotate:'<path d="M3 4v6h6M3.5 10a9 9 0 1 1 .4 6"/>',
 erase:'<path d="m4 14 9-10a2 2 0 0 1 3 0l5 4q1.5 1.5 0 3L12 21H9l-5-4q-1.5-1.5 0-3Zm4-4 9 8m-6 3h11"/>',
 back:'<path d="M10 5h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9L2 12l7-7Zm1 4 6 6m0-6-6 6"/>',
 info:'<circle cx="12" cy="12" r="9.4"/><path d="M12 11v5m0-9h.01"/>',
 bulb:'<path d="M9 17c0-3-4-4-4-8a7 7 0 1 1 14 0c0 4-4 5-4 8H9Zm1 4h4M12 17v-6l-2-2m2 2 2-2"/>',
 send:'<path d="m21.5 3-7 18-4-8-8-3 19-7Zm0 0-11 10"/>',
 history:'<path d="M3 5v5h5M3.5 9a9 9 0 1 1 .5 7M12 7v5l3 2"/>',
 chart:'<path d="M4 21h16M5 17v-5m7 5V4m7 13V8" stroke-width="2.4"/>',
 arrow:'<path d="M3 12h18m-7-7 7 7-7 7"/>',
 next:'<path d="m9 5 7 7-7 7"/>',
 spark:'<path d="m10.5 3 2.2 6.5 6.3 2.5-6.3 2.4-2.2 6.6-2.2-6.6L2 12l6.3-2.5L10.5 3ZM20 2v5m-2.5-2.5h5m-2 12V21m-2.3-2h4.6"/>',
 download:'<path d="M12 3v12l5-5m-5 5-5-5M3 15v4q0 2 2 2h14q2 0 2-2v-4"/>',
 upload:'<path d="M12 15V3l5 5m-5-5-5 5M3 15v4q0 2 2 2h14q2 0 2-2v-4"/>',
 shield:'<path d="M12 2 3 6c0 8 2 13 9 16 7-3 9-8 9-16ZM8 12l3 3 5-6"/>',
 run:'<path d="M6 3v18l15-9L6 3Z"/>',
 terminal:'<rect x="2" y="4" width="20" height="16" rx="3"/><path d="m6 8 4 4-4 4m7 0h4"/>',
 clock:'<circle cx="12" cy="12" r="9.5"/><path d="M12 6v6l4 2"/>',
 x:'<path d="m6 6 12 12M18 6 6 18"/>',
 ok:'<path d="m4.5 12.5 5 5L20 6" stroke-width="2.5"/>',
 clipboard:'<rect x="5" y="4" width="14" height="17" rx="2"/><rect x="8" y="2" width="8" height="4" rx="1"/><path d="M9 11h6m-6 5h4"/>',
 user:'<circle cx="12" cy="8" r="4"/><path d="M4 21v-3c0-5 16-5 16 0v3"/>',
 Y:'<circle cx="9.5" cy="12" r="7.5" fill="currentColor" fill-opacity=".3"/><circle cx="15" cy="12" r="7" fill="currentColor" fill-opacity=".18"/><circle cx="10" cy="12" r="1.7" stroke="none" fill="currentColor"/>',
 G:'<rect x="2" y="5" width="7" height="14" rx="2" fill="currentColor" fill-opacity=".3"/><rect x="15" y="5" width="7" height="14" rx="2" fill="currentColor" fill-opacity=".3"/><path d="M12 2v20" stroke-dasharray="2 3"/>',
 R:'<path stroke-width="2.5" d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2m3 6a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2"/>',
 L:'<path d="m4 17 5-8 6 6 5-10"/><g fill="currentColor" stroke="none"><circle cx="4" cy="17" r="2.6"/><circle cx="9" cy="9" r="2.6"/><circle cx="15" cy="15" r="2.6"/><circle cx="20" cy="5" r="2.6"/></g>',
 crown:'<path fill="currentColor" d="M3 7l5 4 4-8 4 8 5-4-2 11H5z"/><path d="M6 21h12"/>',
};
let icSeq=0;
function ico(key,sz=20){
 if(key==='cup'){
  const id='gold'+icSeq++;
  return '<svg width="30" height="30" viewBox="0 0 32 32" aria-hidden="true"><defs><linearGradient id="'+id+'" x2="1" y2=".4"><stop stop-color="#ffe695"/><stop offset=".5" stop-color="#ffcc4d"/><stop offset="1" stop-color="#f28520"/></linearGradient></defs><path stroke="#ffba3c" stroke-width="2.8" d="M10 7H3q0 10 9 10m10-10h7q0 10-9 10" fill="none"/><path fill="url(#'+id+')" d="M7 4q0 15 7.3 16v3L10 26h12l-4.3-3v-3Q25 19 25 4Z"/><rect x="6" y="3" rx="1.4" width="20" height="3" fill="#ffec96"/><path d="m16 7 1.6 3.2 3.4.5-2.5 2.4.6 3.3-3.1-1.6-3.1 1.6.6-3.3-2.5-2.4 3.4-.5Z" fill="#fff6c7"/><rect x="8" y="25" width="16" height="4" rx="1.5" fill="#ffbf42"/></svg>';
 }
 return '<svg width="'+sz+'" height="'+sz+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(glyphs[key]||'')+'</svg>';
}
document.querySelectorAll('[data-icon]').forEach(n=>n.innerHTML=ico(n.dataset.icon));
