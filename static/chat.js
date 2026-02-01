function start() {
  const withUser = document.getElementById("with").value;

  fetch("/start_chat", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({with: withUser})
  })
}

function send() {
  const withUser = document.getElementById("with").value;
  const msg = document.getElementById("msg").value;

  fetch("/send", {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify({to: withUser, msg: msg})
  }).then(() => load(withUser));
}

function load(withUser) {
  fetch("/messages/" + withUser)
    .then(res => res.json())
    .then(data => {
      const box = document.getElementById("box");
      box.innerHTML = "";
      data.forEach(m => {
        const li = document.createElement("li");
        li.innerText = m[0] + ": " + m[1];
        box.appendChild(li);
      });
    });
}
