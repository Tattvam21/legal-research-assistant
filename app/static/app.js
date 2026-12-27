// An answer can take 30 seconds, so stop a second click from asking again.
document.addEventListener("submit", (event) => {
    const button = event.target.querySelector("button");
    button.disabled = true;
    button.textContent = "Please wait...";
});

// The browser's Back button can bring back the old page with its button still off.
window.addEventListener("pageshow", (event) => {
    if (event.persisted) {
        location.reload();
    }
});

const printButton = document.getElementById("print");
if (printButton) {
    printButton.addEventListener("click", () => window.print());
}