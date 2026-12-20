/* 班级表单的学科菜单与日历，原字段继续提供提交值。 */
function createHomeworkControls(subject, date, dialog) {
    const today = () => formatDate(new Date());
    function formatDate(value) {
        return [value.getFullYear(), String(value.getMonth() + 1).padStart(2, "0"),
            String(value.getDate()).padStart(2, "0")].join("-");
    }
    let opened = null;
    function close(restore = false) {
        if (!opened) return;
        const control = opened;
        opened = null;
        control.panel.hidePopover();
        control.trigger.setAttribute("aria-expanded", "false");
        if (restore) control.trigger.focus();
    }
    function build(field, kind, title) {
        const trigger = document.createElement("button");
        trigger.type = "button";
        trigger.id = field.id + "-trigger";
        trigger.className = "picker-trigger picker-" + kind;
        trigger.setAttribute("aria-label", title);
        trigger.setAttribute("aria-haspopup", kind === "subject" ? "listbox" : "dialog");
        trigger.setAttribute("aria-expanded", "false");
        const label = dialog.querySelector('label[for="' + field.id + '"]');
        label.htmlFor = trigger.id;
        const panel = document.createElement("div");
        panel.id = field.id + "-panel";
        panel.className = "picker-panel";
        panel.setAttribute("popover", "manual");
        panel.setAttribute("role", kind === "subject" ? "listbox" : "dialog");
        panel.setAttribute("aria-label", title);
        trigger.setAttribute("aria-controls", panel.id);
        field.hidden = true;
        // 校验仍由原生字段完成，并将提示定位到可见按钮。
        field.addEventListener("invalid", event => {
            event.preventDefault();
            trigger.focus();
            document.getElementById("publish-message").textContent = "请选择" + title + "。";
        });
        field.after(trigger, panel);
        const control = {field, trigger, panel};
        trigger.addEventListener("click", () => {
            if (opened === control) return close();
            close();
            control.render();
            panel.showPopover();
            opened = control;
            trigger.setAttribute("aria-expanded", "true");
            const rect = trigger.getBoundingClientRect();
            const width = Math.min(kind === "subject" ? rect.width : 288, innerWidth - 32);
            panel.style.width = width + "px";
            panel.style.left = Math.max(16, Math.min(rect.left, innerWidth - width - 16)) + "px";
            panel.style.maxHeight = (innerHeight - 32) + "px";
            const height = panel.getBoundingClientRect().height;
            panel.style.top = Math.max(16, Math.min(rect.bottom + 8, innerHeight - height - 16)) + "px";
            (panel.querySelector('[aria-selected="true"], [aria-current="date"]') ||
                panel.querySelector("button")).focus();
        });
        return control;
    }
    function button(text, label, handler) {
        const node = document.createElement("button");
        node.type = "button";
        node.textContent = text;
        if (label) node.setAttribute("aria-label", label);
        node.addEventListener("click", handler);
        return node;
    }
    const subjects = subject ? build(subject, "subject", "学科") : null;
    if (subjects) subjects.render = () => {
        subjects.panel.replaceChildren();
        for (const option of subject.options) {
            if (!option.value) continue;
            const node = button(option.textContent, null, () => {
                subject.value = option.value;
                refresh();
                close(true);
            });
            node.setAttribute("role", "option");
            node.setAttribute("aria-selected", String(subject.value === option.value));
            subjects.panel.appendChild(node);
        }
    };
    if (subjects) subjects.panel.addEventListener("keydown", event => {
        if (!["ArrowDown", "ArrowUp", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        const options = [...subjects.panel.children];
        const index = options.indexOf(document.activeElement);
        const target = event.key === "Home" ? 0 : event.key === "End" ? options.length - 1 :
            (index + (event.key === "ArrowDown" ? 1 : -1) + options.length) % options.length;
        options[target].focus();
    });
    const calendar = build(date, "date", "作业日期");
    let month;
    calendar.render = () => {
        month = new Date((date.value || today()) + "T12:00:00");
        month.setDate(1);
        drawCalendar();
    };
    function selectDay(day) {
        date.value = day;
        refresh();
        close(true);
        date.dispatchEvent(new Event("change", {bubbles: true}));
    }
    function drawCalendar() {
        const panel = calendar.panel;
        panel.replaceChildren();
        const header = document.createElement("div");
        header.className = "calendar-header";
        const heading = document.createElement("strong");
        heading.textContent = month.getFullYear() + " 年 " + (month.getMonth() + 1) + " 月";
        heading.setAttribute("aria-live", "polite");
        const moveMonth = amount => {
            month.setMonth(month.getMonth() + amount);
            drawCalendar();
            panel.querySelector(amount < 0 ? ".previous-month" : ".next-month").focus();
        };
        const prev = button("‹", "上个月", () => moveMonth(-1));
        prev.className = "previous-month";
        const next = button("›", "下个月", () => moveMonth(1));
        next.className = "next-month";
        header.append(prev, heading, next);
        const weekdays = document.createElement("div");
        weekdays.className = "calendar-grid calendar-week";
        for (const name of ["一", "二", "三", "四", "五", "六", "日"]) {
            const day = document.createElement("span");
            day.textContent = name;
            weekdays.appendChild(day);
        }
        const grid = document.createElement("div");
        grid.className = "calendar-grid";
        const start = (month.getDay() + 6) % 7;
        const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
        for (let i = 0; i < start; i++) grid.appendChild(document.createElement("span"));
        for (let i = 1; i <= count; i++) {
            const value = formatDate(new Date(month.getFullYear(), month.getMonth(), i));
            const day = button(String(i), value, () => selectDay(value));
            day.dataset.date = value;
            day.setAttribute("aria-pressed", String(date.value === value));
            if (value === today()) day.setAttribute("aria-current", "date");
            grid.appendChild(day);
        }
        panel.append(header, weekdays, grid, button("今天", "选择今天", () => selectDay(today())));
    }
    calendar.panel.addEventListener("keydown", event => {
        const delta = {ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7}[event.key];
        if (!delta || !event.target.dataset.date) return;
        event.preventDefault();
        const target = new Date(event.target.dataset.date + "T12:00:00");
        target.setDate(target.getDate() + delta);
        month = new Date(target.getFullYear(), target.getMonth(), 1);
        drawCalendar();
        calendar.panel.querySelector('[data-date="' + formatDate(target) + '"]').focus();
    });
    function refresh() {
        if (subjects) {
            subjects.trigger.textContent = subject.value || "请选择学科";
            subjects.trigger.classList.toggle("is-placeholder", !subject.value);
        }
        calendar.trigger.textContent = date.value ? date.value.replaceAll("-", " / ") : "请选择日期";
    }
    document.addEventListener("pointerdown", event => {
        if (opened && !opened.panel.contains(event.target) && !opened.trigger.contains(event.target)) close();
    });
    dialog.addEventListener("keydown", event => {
        if (event.key === "Escape" && opened) {
            event.preventDefault();
            event.stopPropagation();
            close(true);
        }
        if (event.key === "Tab" && opened) close();
    });
    dialog.addEventListener("close", () => close());
    dialog.addEventListener("scroll", () => close(), {passive: true});
    window.addEventListener("resize", () => close());
    refresh();
    return {today, refresh};
}
