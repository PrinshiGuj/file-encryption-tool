// Show / hide password
document.querySelectorAll("[data-toggle-password]").forEach(function (btn) {
  btn.addEventListener("click", function () {
    var input = document.querySelector(btn.dataset.togglePassword);
    var show = input.type === "password";
    input.type = show ? "text" : "password";
    btn.innerHTML = show ? '<i class="bi bi-eye-slash"></i>' : '<i class="bi bi-eye"></i>';
  });
});

// Password strength meter (encrypt page)
var pw = document.getElementById("password");
var bar = document.getElementById("strength-bar");
var text = document.getElementById("strength-text");
if (pw && bar) {
  pw.addEventListener("input", function () {
    var v = pw.value, score = 0;
    if (v.length >= 8) score++;
    if (v.length >= 12) score++;
    if (/[a-z]/.test(v) && /[A-Z]/.test(v)) score++;
    if (/\d/.test(v)) score++;
    if (/[^A-Za-z0-9]/.test(v)) score++;
    var levels = [["Very weak", "bg-danger"], ["Weak", "bg-danger"], ["Fair", "bg-warning"],
                  ["Good", "bg-info"], ["Strong", "bg-success"], ["Very strong", "bg-success"]];
    bar.style.width = (score / 5 * 100) + "%";
    bar.className = "progress-bar " + levels[score][1];
    text.textContent = v ? "Strength: " + levels[score][0] : text.textContent;
  });
}

// Random password generator (uses the browser's secure random generator)
var gen = document.getElementById("generate-btn");
if (gen) {
  gen.addEventListener("click", function () {
    var chars = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%^&*";
    var arr = new Uint32Array(16), out = "";
    crypto.getRandomValues(arr);
    arr.forEach(function (n) { out += chars[n % chars.length]; });
    pw.value = out;
    document.getElementById("confirm_password").value = out;
    pw.type = "text";
    pw.dispatchEvent(new Event("input"));
    alert("Password generated. Copy and save it now - it cannot be recovered later.");
  });
}

// Confirm password check
var form = document.getElementById("encrypt-form");
if (form) {
  form.addEventListener("submit", function (e) {
    var c = document.getElementById("confirm_password");
    if (pw.value !== c.value) {
      e.preventDefault();
      c.classList.add("is-invalid");
    }
  });
}

// Confirm before dangerous actions (forms with data-confirm)
document.querySelectorAll("form[data-confirm]").forEach(function (f) {
  f.addEventListener("submit", function (e) {
    if (!confirm(f.dataset.confirm)) e.preventDefault();
  });
});
