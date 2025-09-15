// static/js/app.js 中的简易工具
function getCookie(name) {
  const v = document.cookie.match('(^|;)\\s*' + name + '\\s*=\\s*([^;]+)');
  return v ? v.pop() : '';
}

async function postJson(url, data) {
  const csrftoken = getCookie('csrftoken');
  const res = await fetch(url, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': csrftoken,
    },
    body: JSON.stringify(data),
    credentials: 'same-origin',
  });
  return res.json();
}

// 用法：先访问一次 /api/ping（拿到 csrftoken），再：
postJson('/api/auth/register', { name:'Alice', email:'a@a.com', password:'Abcd1234!' })
  .then(j => console.log('register:', j));
