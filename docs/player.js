// Exact cut times from the MP4 chapter tracks. Times are measured in film seconds.
const chapters = [
  [0, '洁净室与整机剖视'], [13, '批次准备与掩模就位'], [17, '进片、预对准与大气传片'],
  [28, '外门闭合与抽气均压'], [35.125, '真空交接、顶针与静电夹持'], [47, '测高、对准与双台并行'],
  [55, '双台换位与首场定位'], [61, '驱动光传输、供锡与接锡'], [68, '预脉冲、液膜与边缘飞散'],
  [81, '主脉冲加热锡靶'], [87, '温度、速度、电荷与光谱'], [96, '膨胀、复合与冷却'],
  [101, '集光与反射投影'], [110, '首场完成、第二场同步与步进'], [122, '第三场中心的剂量累积'],
  [130, '单场回看与曝光窗口'], [140, '反射掩模剖面'], [146, '空中像与离焦对照'],
  [151, '光刻胶吸收与潜像'], [166, '回到整片、逐场写入'], [178, '双台回程与解吸取片'],
  [186, '返回气闸与隔离复压'], [195.5, '接回晶圆、送回轨道']
];
const shots = ['进片与预对准', '大气机械臂', '气闸与执行器', '顶针与静电吸附盘', '晶圆测高探头',
               '双台交错换位', '集光与供接锡', '照明级镜架', '投影出射筒'];
const id = key => document.getElementById(key);
const pad = n => String(n).padStart(2, '0');
const clock = t => pad(Math.floor(t / 60)) + ':' + pad(Math.floor(t % 60));
const film = id('film'), detail = id('detail'), cinema = id('cinema');
const list = id('playlist'), contents = id('chapter-list'), toggle = id('show-all');
let active = -1;

function selectChapter(i) {
  if (active === i) return;
  active = i;
  id('chapter-number').textContent = pad(i + 1) + ' / ' + chapters.length;
  id('playing-title').textContent = chapters[i][1];
  id('previous').disabled = !i;
  id('next').disabled = i === chapters.length - 1;
  const entry = list.children[i];
  list.querySelector('[aria-current]')?.removeAttribute('aria-current');
  entry.setAttribute('aria-current', 'true');
  const edge = entry.getBoundingClientRect(), visible = list.getBoundingClientRect();
  if (edge.top < visible.top || edge.bottom > visible.bottom) {
    list.scrollTop += edge.top - visible.top - (visible.height - edge.height) / 2;
  }
}

function play() {
  film.play().catch(error => {
    if (error.name !== 'AbortError') id('film-error').hidden = false;
  });
}
function watch(i) {
  detail.pause();
  if (!cinema.open) {
    cinema.showModal();
    id('toggle').focus({preventScroll:true});
  }
  if (i !== undefined) film.currentTime = chapters[i][0];
  else if (film.ended) film.currentTime = 0;
  selectChapter(i ?? chapters.findLastIndex(([t]) => t <= film.currentTime));
  play();
}

chapters.forEach(([t, title], i) => {
  const button = document.createElement('button');
  button.className = 'chapter';
  button.dataset.ch = i;
  const time = document.createElement('time');
  time.textContent = clock(t);
  button.append(time, title);
  contents.append(button);
  list.append(button.cloneNode(true));
});
document.querySelectorAll('[data-ch]').forEach(button => {
  button.onclick = () => watch(Number(button.dataset.ch));
});
toggle.onclick = () => {
  contents.hidden = !contents.hidden;
  toggle.setAttribute('aria-expanded', !contents.hidden);
  toggle.querySelector('span').textContent = contents.hidden ? '全部 23 章' : '收起章节';
};
id('start').onclick = () => watch();
id('exit').onclick = () => cinema.close();
id('previous').onclick = () => watch(active - 1);
id('next').onclick = () => watch(active + 1);
id('rate').onchange = event => { film.playbackRate = Number(event.target.value); };
cinema.onclick = event => { if (event.target === cinema) cinema.close(); };
cinema.onclose = () => {
  film.pause();
  const resume = film.currentTime > 0 && !film.ended;
  id('start').querySelector('span').textContent = resume ? '继续播放' : '播放全片';
  id('start').querySelector('time').textContent = resume ? clock(film.currentTime) : '03:24';
  active = -1;
};
const progress = id('progress'), view = id('view'), fullscreen = id('fullscreen');
function control(button, label, icon) {
  button.setAttribute('aria-label', label);
  button.querySelector('use').setAttribute('href', '#' + icon);
}
film.onwaiting = () => { id('loading').hidden = false; };
film.onplaying = () => {
  id('film-error').hidden = true;
  id('loading').hidden = true;
  control(id('toggle'), '暂停', 'pause');
};
film.onpause = () => {
  id('loading').hidden = true;
  control(id('toggle'), '播放', 'play');
};
film.onerror = () => {
  id('loading').hidden = true;
  id('film-error').hidden = false;
};
film.onclick = id('toggle').onclick = () => film.paused ? play() : film.pause();
progress.oninput = () => { film.currentTime = Number(progress.value); };
film.ontimeupdate = () => {
  if (!cinema.open) return;
  selectChapter(chapters.findLastIndex(([t]) => t <= film.currentTime));
  progress.value = film.currentTime;
  progress.style.setProperty('--at', 100 * film.currentTime / progress.max + '%');
  const time = clock(film.currentTime) + ' / ' + clock(progress.max);
  id('position').value = time;
  progress.setAttribute('aria-valuetext', time);
};
fullscreen.hidden = !document.fullscreenEnabled && !film.webkitEnterFullscreen;
fullscreen.onclick = () => {
  if (document.fullscreenElement) document.exitFullscreen();
  else if (document.fullscreenEnabled) view.requestFullscreen();
  else film.webkitEnterFullscreen();
};
document.addEventListener('fullscreenchange', () => {
  if (document.fullscreenElement) control(fullscreen, '退出全屏', 'shrink');
  else control(fullscreen, '全屏', 'expand');
});
cinema.onkeydown = event => {
  if (event.target.tagName === 'SELECT') return;
  if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
    event.preventDefault();
    film.currentTime += event.key === 'ArrowRight' ? 5 : -5;
  } else if (event.code === 'Space' && event.target.tagName !== 'BUTTON') {
    event.preventDefault();
    id('toggle').click();
  }
};

shots.forEach((name, i) => {
  const button = document.createElement('button');
  button.title = clock(3 * i) + '　' + name;
  button.setAttribute('aria-label', button.title);
  button.onclick = () => {
    detail.currentTime = i * 3;
    detail.play();
  };
  id('shots').append(button);
});
function markShot() {
  const i = Math.min(shots.length - 1, Math.floor(detail.currentTime / 3));
  id('shot-name').textContent = pad(i + 1) + '　' + shots[i];
  id('shot-time').textContent = clock(detail.currentTime) + ' / 00:27';
  id('shots').querySelector('[aria-current]')?.removeAttribute('aria-current');
  id('shots').children[i].setAttribute('aria-current', 'true');
}
detail.ontimeupdate = markShot;
markShot();
