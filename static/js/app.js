
(function () {
    const THEME_KEY = "lifeos-theme";

    function applySavedTheme() {
        const savedTheme = localStorage.getItem(THEME_KEY);

        document.body.classList.toggle(
            "dark-theme",
            savedTheme === "dark"
        );

        updateThemeButton();
    }

    function updateThemeButton() {
        const button = document.getElementById("theme-toggle");

        if (!button) {
            return;
        }

        const isDark = document.body.classList.contains("dark-theme");

        button.textContent = isDark
            ? "Switch to light mode"
            : "Switch to dark mode";
    }

    function initializeTheme() {
        applySavedTheme();

        const button = document.getElementById("theme-toggle");

        if (button) {
            button.addEventListener("click", function () {
                const isDark = document.body.classList.toggle("dark-theme");

                localStorage.setItem(
                    THEME_KEY,
                    isDark ? "dark" : "light"
                );

                updateThemeButton();
            });
        }
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeTheme
        );
    } else {
        initializeTheme();
    }

    function initializeScheduleFilters() {
        const buttons = document.querySelectorAll(".schedule-filter");
        const activities = document.querySelectorAll(".schedule-activity");

        if (!buttons.length || !activities.length) {
            return;
        }

        function getLocalDate() {
            const now = new Date();
            const year = now.getFullYear();
            const month = String(now.getMonth() + 1).padStart(2, "0");
            const day = String(now.getDate()).padStart(2, "0");

            return `${year}-${month}-${day}`;
        }

        buttons.forEach(function (button) {
            button.addEventListener("click", function () {
                const filter = button.dataset.filter;
                const today = getLocalDate();

                activities.forEach(function (activity) {
                    const activityDate = activity.dataset.date;
                    let visible = true;

                    if (filter === "today") {
                        visible = activityDate === today;
                    } else if (filter === "upcoming") {
                        visible = activityDate > today;
                    } else if (filter === "past") {
                        visible = activityDate < today;
                    }

                    activity.hidden = !visible;
                });

                buttons.forEach(function (item) {
                    item.classList.toggle("active", item === button);
                });
            });
        });
    }

    initializeScheduleFilters();

/* LifeOS live date and time */

(function initializeLifeOSClock() {
    const clock = document.getElementById("lifeos-clock");
    const dateDisplay = document.getElementById("lifeos-date");

    if (!clock || !dateDisplay) {
        return;
    }

    function updateClock() {
        const now = new Date();

        clock.textContent = now.toLocaleTimeString([], {
            hour: "2-digit",
            minute: "2-digit",
            second: "2-digit"
        });

        dateDisplay.textContent = now.toLocaleDateString([], {
            weekday: "long",
            year: "numeric",
            month: "long",
            day: "numeric"
        });
    }

    updateClock();
    setInterval(updateClock, 1000);
})();

})();
