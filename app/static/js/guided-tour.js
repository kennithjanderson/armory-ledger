(() => {
    "use strict";

    const url = new URL(window.location.href);
    if (url.searchParams.get("tour") !== "1") return;

    const steps = [
        {
            path: "/dashboard",
            selector: ".dashboard-summary",
            title: "Your dashboard",
            text: "This overview summarizes records in your own account and links to the main sections. The tour is read-only; it will not add or change anything.",
        },
        {
            path: "/firearms",
            selector: '.inventory-toolbar a[href="/firearms/new"]',
            title: "Firearms",
            text: "This button starts a firearm record in your inventory. Optional details can be left blank. Any shared section below remains under its existing access rules and stays collapsed unless you open it.",
        },
        {
            path: "/ammunition",
            selector: '.inventory-toolbar a[href="/ammunition/new"]',
            title: "Ammunition",
            text: "Use this button to add an ammunition lot. Your own lots are grouped by caliber; any shared section remains under its existing access rules and stays collapsed unless opened.",
        },
        {
            path: "/accessories",
            selector: '.inventory-toolbar a[href="/accessories/new"]',
            title: "Accessories",
            text: "Use this button to add an accessory such as a magazine, optic, or case. Shared sections are shown only where your current account already has access and remain collapsed unless opened.",
        },
        {
            path: "/range",
            selector: '.inventory-toolbar a[href="/range/new"]',
            title: "Shooting Log",
            text: "This button starts a Shooting Log entry. The tour will not create a session. Shared activity sections remain under their existing access rules and stay collapsed unless opened.",
        },
    ];

    const requestedIndex = Number.parseInt(url.searchParams.get("tour_step") || "0", 10);
    const step = steps[requestedIndex];
    const currentPath = window.location.pathname.replace(/\/+$/, "") || "/";
    if (!Number.isInteger(requestedIndex) || !step || currentPath !== step.path) {
        url.searchParams.delete("tour");
        url.searchParams.delete("tour_step");
        window.history.replaceState({}, "", url.pathname + url.search + url.hash);
        return;
    }

    const target = document.querySelector(step.selector);
    if (target) {
        target.classList.add("guided-tour-highlight");
        target.scrollIntoView({ behavior: "smooth", block: "center" });
    }

    const panel = document.createElement("aside");
    panel.className = "guided-tour-panel";
    panel.setAttribute("aria-label", "Armory Ledger guided tour");
    panel.setAttribute("aria-live", "polite");

    const progress = document.createElement("p");
    progress.className = "guided-tour-progress";
    progress.textContent = `Tour ${requestedIndex + 1} of ${steps.length}`;

    const heading = document.createElement("h2");
    heading.textContent = step.title;

    const description = document.createElement("p");
    description.textContent = step.text;

    const actions = document.createElement("div");
    actions.className = "guided-tour-actions";

    const next = document.createElement("button");
    next.type = "button";
    next.textContent = requestedIndex === steps.length - 1 ? "Finish tour" : "Next";
    next.addEventListener("click", () => {
        if (requestedIndex === steps.length - 1) {
            window.location.assign("/dashboard");
            return;
        }
        const nextStep = new URLSearchParams({ tour: "1", tour_step: String(requestedIndex + 1) });
        window.location.assign(`${steps[requestedIndex + 1].path}?${nextStep.toString()}`);
    });

    const exit = document.createElement("button");
    exit.type = "button";
    exit.className = "guided-tour-exit";
    exit.textContent = "Skip tour";
    exit.addEventListener("click", () => window.location.assign("/dashboard"));

    actions.append(next, exit);
    panel.append(progress, heading, description, actions);
    document.body.append(panel);
    next.focus({ preventScroll: true });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") window.location.assign("/dashboard");
    });
})();
