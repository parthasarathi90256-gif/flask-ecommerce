document.addEventListener("input", (event) => {
    if (event.target.matches('input[type="number"]')) {
        const min = Number(event.target.min || 0);
        const max = Number(event.target.max || 999);
        const value = Number(event.target.value || min);
        if (value > max) event.target.value = max;
        if (value < min) event.target.value = min;
    }
});
