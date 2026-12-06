// Local-file review: no network, storage, analytics or pre-filled verdicts
function csvCell(value) { return '"' + String(value).replaceAll('"', '""') + '"' }
function updateStatus() {
  const all = document.querySelectorAll('input[type=radio]:checked').length
  const draw = PACK.draw.filter(id => document.querySelector(`#${id} input[type=radio]:checked`)).length
  document.querySelector('#status').textContent = `${draw}/10 random finds answered · ${all} total`
}
document.querySelectorAll('[data-hazard]').forEach(input => input.addEventListener('change', () => {
  input.closest('article').querySelector(`[data-zone="${input.dataset.hazard}"]`).style.display = input.checked ? '' : 'none'
}))
document.querySelectorAll('.clear').forEach(button => button.addEventListener('click', () => {
  button.closest('article').querySelectorAll('[type=radio]').forEach(input => { input.checked = false })
  updateStatus()
}))
document.querySelectorAll('[type=radio]').forEach(input => input.addEventListener('change', updateStatus))
document.querySelector('#download').addEventListener('click', () => {
  const reviewer = document.querySelector('#reviewer').value.trim()
  const date = document.querySelector('#date').value
  if (!reviewer || !date || !document.querySelector('#outside').checked) {
    alert('Enter your initials (or outside reviewer 1), date, and confirm you are outside the team first')
    return
  }
  const rows = [['pack_id','reviewer','date','outside_team','find_id','verdict','note']]
  const order = [...PACK.draw, ...PACK.population.filter(id => !PACK.draw.includes(id))]
  order.forEach(id => {
    const card = document.getElementById(id)
    const verdict = card.querySelector('[type=radio]:checked')?.value || ''
    rows.push([PACK.pack_id, reviewer, date, 'yes', id, verdict, card.querySelector('textarea').value])
  })
  const blob = new Blob([rows.map(row => row.map(csvCell).join(',')).join('\r\n') + '\r\n'], {type:'text/csv;charset=utf-8'})
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `seattle-human-review-${date}.csv`
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
})
document.querySelectorAll('a[href^="#seattle-"]').forEach(link => link.addEventListener('click', () => {
  const target = document.querySelector(link.getAttribute('href'))
  const details = target?.closest('details')
  if (details) details.open = true
}))
