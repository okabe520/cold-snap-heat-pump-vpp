(() => {
  for (const explorer of document.querySelectorAll('[data-explorer]')) {
    explorer.hidden = false;
    const input = explorer.querySelector('input');
    const output = explorer.querySelector('output');
    function update() {
      const x = Number(input.value);
      output.textContent = explorer.dataset.explorer === 'reward'
        ? x.toFixed(1) + ' kWh · Linear $' + (1.5 * x).toFixed(2) + ' · Quadratic $' + (1.5 * x + .625 * x * x).toFixed(2)
        : x.toFixed(1) + ' °F · ' + (.4160762340266421 * x * x).toFixed(3) + ' USD-equivalent/h';
    }
    input.addEventListener('input', update);
    update();
  }
})();
