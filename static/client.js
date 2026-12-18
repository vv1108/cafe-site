'use strict';
const $ = id => document.getElementById(id);
let cafes = [], position = {lat:35.1595,lng:126.8526}, userLocated = false, map = null, markers = [], page = 1, hasMore = false;
const rad = d => d * Math.PI / 180;
function distance(c) {
  const a = Math.sin(rad(c.lat-position.lat)/2)**2 + Math.cos(rad(position.lat))*Math.cos(rad(c.lat))*Math.sin(rad(c.lng-position.lng)/2)**2;
  return 12742 * Math.atan2(Math.sqrt(a),Math.sqrt(1-a));
}
function renderMap(items) {
  if (!map) return;
  markers.forEach(m => m.setMap(null)); markers = [];
  items.forEach(c => {
    const m = new kakao.maps.Marker({map,position:new kakao.maps.LatLng(c.lat,c.lng),title:c.name});
    kakao.maps.event.addListener(m,'click',()=>detail(c.id));markers.push(m);
  });
  if (items.length) {
    const bounds = new kakao.maps.LatLngBounds();
    items.forEach(c => bounds.extend(new kakao.maps.LatLng(c.lat,c.lng)));
    map.setBounds(bounds);
  }
}
function detail(id) {
  const c = cafes.find(x=>x.id===id); if (!c) return;
  const root=$('modalContent');root.replaceChildren();
  const h=document.createElement('h2');h.textContent=c.name;
  const p=document.createElement('p');p.textContent=c.category+' · '+c.address;
  const phone=document.createElement('p');phone.textContent=c.phone ? '전화: '+c.phone : '전화번호 정보 없음';
  const notice=document.createElement('p');notice.className='muted';notice.textContent='영업시간·예약·내부 사진·좌석·블루리본 정보는 별도 매장 데이터가 필요합니다.';
  const link=document.createElement('a');link.textContent='카카오맵에서 매장 보기 ↗';link.href=c.link || 'https://map.kakao.com/';link.target='_blank';link.rel='noopener noreferrer';
  root.append(h,p,phone,notice,link);$('modal').showModal();
}
function render() {
  const sort=$('sort').value;
  const items=[...cafes].sort((a,b)=>sort==='distance'?distance(a)-distance(b):0);
  $('count').textContent=items.length;
  $('cards').replaceChildren();
  for (const c of items) {
    const card=document.createElement('article');card.className='card';
    const photo=document.createElement('div');photo.className='photo';photo.textContent='☕';photo.setAttribute('aria-label','내부 사진 미제공');
    const body=document.createElement('div');body.className='body';
    const h=document.createElement('h3');h.textContent=c.name;
    const sub=document.createElement('p');sub.className='sub';sub.textContent=c.category+' · '+distance(c).toFixed(1)+'km';
    const addr=document.createElement('p');addr.className='details';addr.textContent=c.address;
    const actions=document.createElement('div');actions.className='actions';
    const detailBtn=document.createElement('button');detailBtn.textContent='상세 보기';detailBtn.addEventListener('click',()=>detail(c.id));
    const linkBtn=document.createElement('button');linkBtn.textContent='카카오맵 ↗';linkBtn.addEventListener('click',()=>window.open(c.link||'https://map.kakao.com/','_blank','noopener'));
    actions.append(detailBtn,linkBtn);body.append(h,sub,addr,actions);card.append(photo,body);$('cards').append(card);
  }
  if (!items.length) {const empty=document.createElement('div');empty.className='empty';empty.textContent='검색된 카페가 없습니다. 위치나 검색 반경을 변경해 보세요.';$('cards').append(empty);}
  $('more').hidden=!hasMore;
  renderMap(items);
}
async function load(append=false) {
  if (!append) {page=1;cafes=[];}
  $('status').textContent='카카오맵에서 카페 검색 중...';
  $('searchBtn').disabled=true;$('more').disabled=true;
  const params=new URLSearchParams({lat:position.lat,lng:position.lng,radius:$('radius').value,page,query:$('query').value.trim()});
  try {
    const response=await fetch('/api/cafes?'+params);
    const data=await response.json();
    if (!response.ok) throw new Error(data.error||'검색 실패');
    const seen=new Set(cafes.map(c=>c.id));
    cafes.push(...data.items.filter(c=>!seen.has(c.id)));
    hasMore=data.hasMore;
    $('status').textContent=(userLocated?'내 위치':'광주 중심')+' 기준 · '+Number($('radius').value)/1000+'km · '+cafes.length+'곳 표시 (API 검색 범위 내)';
  } catch(e) {hasMore=false;$('status').textContent=e.message;}
  finally {$('searchBtn').disabled=false;$('more').disabled=false;render();}
}
async function initMap() {
  try {
    const config=await (await fetch('/api/config')).json();
    if (!config.mapKey) {$('map').textContent='KAKAO_JAVASCRIPT_KEY를 설정하면 지도가 표시됩니다.';return;}
    const script=document.createElement('script');
    script.src='https://dapi.kakao.com/v2/maps/sdk.js?autoload=false&appkey='+encodeURIComponent(config.mapKey);
    script.onload=()=>{
      if(!window.kakao?.maps){$('map').textContent='카카오맵 SDK를 불러오지 못했습니다.';return;}
      kakao.maps.load(()=>{map=new kakao.maps.Map($('map'),{center:new kakao.maps.LatLng(position.lat,position.lng),level:5});renderMap(cafes);});
    };
    script.onerror=()=>{$('map').textContent='지도 로드 실패: JavaScript 키와 등록 도메인을 확인해 주세요.';};
    document.head.append(script);
  } catch(e) {$('map').textContent='지도 설정을 불러오지 못했습니다.';}
}
$('searchBtn').addEventListener('click',()=>load());
$('query').addEventListener('keydown',e=>{if(e.key==='Enter')load();});
$('radius').addEventListener('change',()=>load());
$('sort').addEventListener('change',render);
$('more').addEventListener('click',()=>{page+=1;load(true);});
$('reset').addEventListener('click',()=>{$('query').value='';$('radius').value='2000';$('sort').value='distance';load();});
$('close').addEventListener('click',()=>$('modal').close());
$('loc').addEventListener('click',()=>{
  if(!navigator.geolocation){$('status').textContent='브라우저가 위치 기능을 지원하지 않습니다.';return;}
  navigator.geolocation.getCurrentPosition(p=>{
    position={lat:p.coords.latitude,lng:p.coords.longitude};userLocated=true;
    if(map)map.setCenter(new kakao.maps.LatLng(position.lat,position.lng));
    load();
  },()=>{$('status').textContent='위치 권한을 허용해 주세요. localhost 또는 HTTPS에서 실행해야 합니다.';},{enableHighAccuracy:true,timeout:10000});
});
// 카카오 로컬 API가 제공하지 않는 필터는 임의 데이터로 작동시키지 않습니다.
['openNow','allDay','delivery','takeout','reservation','new','ribbon','visit','menu','mood'].forEach(id=>{$(id).disabled=true;$(id).title='매장 상세 데이터 연결 후 사용 가능';});
for(const v of ['rating','reviews','new','recommended']) {const o=$('sort').querySelector('option[value="'+v+'"]');if(o)o.disabled=true;}
$('sort').value='distance';initMap();load();
