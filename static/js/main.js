document.addEventListener("DOMContentLoaded", () => {
    const dateInput = document.querySelector('input[name="appointment_date"]');
    if (dateInput) {
        const today = new Date().toISOString().split("T")[0];
        dateInput.setAttribute("min", today);
    }

    document.querySelectorAll(".alert").forEach((alert) => {
        setTimeout(() => {
            bootstrap.Alert.getOrCreateInstance(alert).close();
        }, 4500);
    });

    const serviceSelect = document.getElementById("serviceSelect");
    const treatmentAreaBox = document.getElementById("treatmentAreaBox");
    const treatmentOptions = document.getElementById("treatmentOptions");
    if (serviceSelect && treatmentAreaBox && treatmentOptions) {
        const options = JSON.parse(serviceSelect.dataset.options || "{}");
        const renderOptions = () => {
            const selected = serviceSelect.options[serviceSelect.selectedIndex];
            const serviceName = selected ? selected.dataset.name : "";
            const areas = options[serviceName] || [];
            treatmentOptions.innerHTML = "";
            treatmentAreaBox.classList.toggle("d-none", areas.length === 0);
            areas.forEach((area) => {
                const id = `area-${area.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`;
                const wrapper = document.createElement("label");
                wrapper.className = "treatment-pill";
                wrapper.setAttribute("for", id);
                wrapper.innerHTML = `<input class="form-check-input me-2" type="checkbox" id="${id}" name="treatment_areas" value="${area}">${area}`;
                treatmentOptions.appendChild(wrapper);
            });
        };
        serviceSelect.addEventListener("change", renderOptions);
        renderOptions();
    }

    const chatForm = document.getElementById("chatForm");
    const chatInput = document.getElementById("chatInput");
    const chatMessages = document.getElementById("chatMessages");
    if (chatForm && chatInput && chatMessages) {
        const addBubble = (text, type) => {
            const bubble = document.createElement("div");
            bubble.className = `chat-bubble ${type}`;
            bubble.textContent = text;
            chatMessages.appendChild(bubble);
            chatMessages.scrollTop = chatMessages.scrollHeight;
        };
        chatForm.addEventListener("submit", async (event) => {
            event.preventDefault();
            const message = chatInput.value.trim();
            if (!message) return;
            addBubble(message, "user");
            chatInput.value = "";
            const response = await fetch("/chatbot", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message }),
            });
            const data = await response.json();
            addBubble(data.answer, "bot");
        });
    }
});
