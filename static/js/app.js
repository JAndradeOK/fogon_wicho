// Mensajes flash con SweetAlert2
document.querySelectorAll('.flash').forEach(f => {
  const icon = {success: 'success', danger: 'error', warning: 'warning', info: 'info'}[f.dataset.cat] || 'info';
  Swal.fire({toast: true, position: 'top', icon, title: f.textContent, showConfirmButton: false, timer: 4000, timerProgressBar: true});
});
// Confirmación antes de enviar formularios con data-confirm
document.addEventListener('submit', e => {
  const f = e.target;
  if (f.dataset.confirm && !f.dataset.ok) {
    e.preventDefault();
    Swal.fire({title: '¿Está seguro?', text: f.dataset.confirm, icon: 'question', showCancelButton: true,
               confirmButtonText: 'Sí, continuar', cancelButtonText: 'No', confirmButtonColor: '#8b1e1e'})
      .then(r => { if (r.isConfirmed) { f.dataset.ok = 1; f.submit(); } });
  }
}, true);
// Botones + / − de cantidades
document.addEventListener('click', e => {
  const b = e.target.closest('[data-paso]');
  if (!b) return;
  const i = document.getElementById(b.dataset.objetivo);
  i.value = Math.max(parseInt(i.min || 0), (parseInt(i.value) || 0) + parseInt(b.dataset.paso));
  i.dispatchEvent(new Event('input', {bubbles: true}));
});
// Aviso de pedidos listos para la mesera (consulta cada 15 s)
(function () {
  const badges = [document.getElementById('badgeListos'), document.getElementById('badgeListos2')].filter(Boolean);
  if (!badges.length) return;
  let previo = null;
  const consultar = () => fetch('/pedidos/api/listos').then(r => r.json()).then(d => {
    badges.forEach(b => { b.textContent = d.listos; b.classList.toggle('d-none', !d.listos); });
    if (previo !== null && d.listos > previo)
      Swal.fire({toast: true, position: 'top', icon: 'success', title: '🔔 Hay un pedido listo en cocina', showConfirmButton: false, timer: 5000});
    previo = d.listos;
  }).catch(() => {});
  consultar(); setInterval(consultar, 15000);
})();
