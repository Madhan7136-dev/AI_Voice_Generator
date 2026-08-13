const textBox = document.getElementById("text");
const counter = document.getElementById("counter");

textBox.addEventListener("input", function () {
    counter.textContent = `${textBox.value.length} / 1000`;
});