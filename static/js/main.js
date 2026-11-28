document.addEventListener("DOMContentLoaded", () => {
  const input = document.getElementById("photoInput");
  const name = document.getElementById("fileName");
  if (input && name) input.addEventListener("change", () => {
    name.textContent = input.files.length ? input.files[0].name : "Pilih foto dari perangkat";
  });
  const search = document.getElementById("tableSearch");
  if (search) search.addEventListener("input", () => {
    const q = search.value.toLowerCase();
    document.querySelectorAll(".admin-report").forEach(card => {
      card.style.display = card.innerText.toLowerCase().includes(q) ? "" : "none";
    });
  });
});
