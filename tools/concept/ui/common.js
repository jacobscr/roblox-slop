const P={
book:'<path d="M12 6.2C10 4.600 7 4.200 3.500 4.600V18.400C7 18 10 18.400 12 20c2-1.600 5-2 8.500-1.600V4.600C17 4.200 14 4.600 12 6.200zM12 6.200V20"/>',
bag:'<path d="M9 3.500h6l-1.500 4C17.800 9 20 13 20 16.300 20 19.600 17.600 20.800 12 20.800S4 19.600 4 16.300C4 13 6.200 9 10.500 7.500zM9.300 7.600h5.400"/>',
tasks:'<path d="M5.500 5H18.500V20.800H5.500zM9 3.200h6v3.400H9zM8.500 11.200l1.200 1.200 2-2.300M8.500 16.200l1.200 1.200 2-2.300M14 11.600h2M14 16.600h2"/>',
settings:'<path d="M3.500 7.500h8M16.500 7.500h4M3.500 16.500h4M12.500 16.500h8"/><circle cx="14" cy="7.500" r="2.500"/><circle cx="10" cy="16.500" r="2.500"/>',
dust:'<path d="M12 2.800l5 6.200-2.700 12h-4.600L7 9zM7 9h10M12 2.800L10.500 9l1.500 12M3.500 14v.01M20.500 15.500v.01"/>',
gift:'<path d="M3.800 9h16.400v11H3.800zM3.800 9l2.200-4.800h12L20.200 9M12 4.200V20M9 13.500h6"/>',
sun:'<circle cx="12" cy="12" r="4"/><path d="M12 2.800v2.400M12 18.800v2.400M2.800 12h2.400M18.800 12h2.400M5.500 5.500l1.700 1.700M16.800 16.800l1.700 1.700M18.500 5.500l-1.700 1.700M7.200 16.800l-1.700 1.700"/>',
chance:'<path d="M12 3l8 4.500v9L12 21l-8-4.500v-9zM4 7.500l8 4.500 8-4.500M12 12v9"/>',
treat:'<path d="M8 3h8v3.200H8zM7.500 6.200h9C18.200 7.700 19 9.200 19 11v7.500c0 1.400-.9 2.300-2.300 2.300H7.300C5.900 20.800 5 19.900 5 18.500V11c0-1.800.8-3.300 2.500-4.800zM5 12h14M5 17h14"/>',
mouse:'<rect x="6" y="3" width="12" height="18" rx="6"/><path d="M12 3v7M6 10h12"/>',
lure:'<path d="M12 12v.01M8.500 15.500a5 5 0 1 1 7 0M5.600 18.400a9 9 0 1 1 12.800 0"/>',
x:'<path d="M6 6l12 12M18 6L6 18"/>',lock:'<path d="M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3"/>',check:'<path d="M5 12.500l4.500 4.500L19 7.500"/>',
up:'<path d="M12 19V6M6.500 11L12 5.500 17.500 11"/>',next:'<path d="M9 5l7 7-7 7"/>',pin:'<path d="M12 21s6.500-6 6.500-11.300A6.500 6.500 0 0 0 5.500 9.700C5.500 15 12 21 12 21z"/><circle cx="12" cy="9.700" r="2.200"/>'};
const ic=(n,s=24,w=1.8)=>`<svg class="ic" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round">${P[n]}</svg>`;
const S=[['tuftle','Tuftle',1,1,12],['blibbo','Blibbo',1,1,9],['wadlo','Wadlo',1,1,7],['blumsy','Blumsy',2,1,5],['lillop','Lillop',2,1,4],['hummbo','Hummbo',3,1,2],['glubbin','Glubbin',3,1,3],['noctulip','Noctulip',4,0,0],['pearlo','Pearlo',4,0,0],['solmellow','Solmellow',5,0,0],['razkorn','Razkorn',6,0,0]].map(([id,name,r,f,c])=>({id,name,r,f,c}));
const places=['Bubble Meadow','Pink Dunes','Crystal Hollow','Frost Lake','Starsea'];
const img=(id,st='')=>`<img src="img/${id}.png" style="${st}">`;
const pips=(n,on,off)=>Array.from({length:6},(_,i)=>`<i class="pip ${i<n?'on':''}"></i>`).join('');
const v=new URLSearchParams(location.search).get('v')||'hud';document.documentElement.className=v;
const touch=()=>`<div class="stick"></div><div class="jump">${ic('up',26,2.2)}</div>`;
