/* HINA 海报播放器
   ?mode=anim（默认）  入场 7 秒后进入 48 秒循环
   ?mode=static        静态海报
   ?mode=rec           录制模式：什么都不做，由 tools/film.js 逐帧控制 */
(function(){
  var root=document.querySelector('.hn'); if(!root) return;
  var mode=new URLSearchParams(location.search).get('mode')||root.dataset.mode||'anim';
  var base=root.className.replace(/\b(ph-intro|hn-run|hn-static)\b/g,'').trim();
  window.HN={root:root,base:base,
    set:function(state){root.className=base+' '+state;},
    /* 录制用：把页面定格到第 t 秒 */
    seek:function(t){
      var st=t<7?'ph-intro':'hn-run', lt=t<7?t:t-7;
      if(root.className!==base+' '+st){root.className=base+' '+st;}
      document.getAnimations().forEach(function(a){a.pause();a.currentTime=lt*1000;});
    }};
  if(mode==='rec') return;
  if(mode==='static'){HN.set('hn-static');return;}
  HN.set('ph-intro'); setTimeout(function(){HN.set('hn-run');},7000);
})();
