const TARGET_DATE = new Date(2026, 11, 18, 1, 33, 0, 0);
// Adjustment: subtract 31 minutes because countdown was showing ~31 minutes ahead.
const ADJUST_MINUTES = 31; // change this number if you need a different offset
const EFFECTIVE_TARGET = new Date(TARGET_DATE.getTime() - ADJUST_MINUTES * 60 * 1000);

const elements = {
	months: document.getElementById("months"),
	days: document.getElementById("days"),
	hours: document.getElementById("hours"),
	minutes: document.getElementById("minutes"),
	seconds: document.getElementById("seconds"),
};

function pad(number) {
	return String(number).padStart(2, "0");
}

function createDigitElements(element) {
	const digits = Array.from(element.querySelectorAll(".digit"));

	if (digits.length === 2) {
		digits.forEach((digit) => {
			const allInners = Array.from(digit.querySelectorAll(".digit-inner"));
			if (allInners.length === 0) {
				const textValue = digit.textContent.trim();
				digit.textContent = "";
				const inner = document.createElement("span");
				inner.className = "digit-inner";
				inner.textContent = textValue || "0";
				digit.appendChild(inner);
			}
			if (allInners.length > 1) {
				allInners.slice(0, -1).forEach((oldNode) => {
					if (oldNode.parentNode === digit) {
						digit.removeChild(oldNode);
					}
				});
			}
		});
		return digits;
	}

	const text = element.textContent.trim().padStart(2, "0");
	element.textContent = "";

	return text.split("").map((char) => {
		const digit = document.createElement("span");
		digit.className = "digit";

		const inner = document.createElement("span");
		inner.className = "digit-inner";
		inner.textContent = char;

		digit.appendChild(inner);
		element.appendChild(digit);
		return digit;
	});
}

function updateDigits(element, value) {
	const digits = createDigitElements(element);
	const chars = pad(value).split("");

	digits.forEach((digit, index) => {
		const currentCandidates = Array.from(digit.querySelectorAll(".digit-inner:not(.digit-change):not(.digit-old)"));
		const current = currentCandidates.length ? currentCandidates[currentCandidates.length - 1] : null;

		if (current && current.textContent === chars[index]) {
			return;
		}

		if (current) {
			current.classList.add("digit-old");
		}

		const next = document.createElement("span");
		next.className = "digit-inner digit-change";
		next.textContent = chars[index];
		digit.appendChild(next);

		next.addEventListener(
			"animationend",
			() => {
				const old = digit.querySelector(".digit-old");
				if (old && old.parentNode === digit) {
					digit.removeChild(old);
				}
				next.classList.remove("digit-change");
			},
			{ once: true }
		);
	});
}

function addMonths(date, months) {
	const next = new Date(date);
	const originalDay = next.getDate();
	next.setMonth(next.getMonth() + months, 1);
	const daysInMonth = new Date(next.getFullYear(), next.getMonth() + 1, 0).getDate();
	next.setDate(Math.min(originalDay, daysInMonth));
	return next;
}

function getCountdownParts() {
	const now = new Date();

	if (now >= EFFECTIVE_TARGET) {
		return { months: 0, days: 0, hours: 0, minutes: 0, seconds: 0 };
	}

	let months = (EFFECTIVE_TARGET.getFullYear() - now.getFullYear()) * 12;
	months += EFFECTIVE_TARGET.getMonth() - now.getMonth();

	let monthAnchor = addMonths(now, months);

	if (monthAnchor > EFFECTIVE_TARGET) {
		months -= 1;
		monthAnchor = addMonths(now, months);
	}

	const remaining = EFFECTIVE_TARGET.getTime() - monthAnchor.getTime();
	const totalSeconds = Math.floor(remaining / 1000);

	const days = Math.floor(totalSeconds / 86400);
	const hours = Math.floor((totalSeconds % 86400) / 3600);
	const minutes = Math.floor((totalSeconds % 3600) / 60);
	const seconds = totalSeconds % 60;

	return { months, days, hours, minutes, seconds };
}

function renderCountdown() {
	const { months, days, hours, minutes, seconds } = getCountdownParts();

	const remainingMilliseconds = EFFECTIVE_TARGET.getTime() - Date.now();
	const clockCard = document.querySelector(".clock-card");
	const hasEnded = remainingMilliseconds <= 0;
	clockCard.classList.toggle("clock-card--urgent", remainingMilliseconds <= 5 * 60 * 60 * 1000 && !hasEnded);
	clockCard.classList.toggle("clock-card--last-hour", remainingMilliseconds <= 60 * 60 * 1000 && !hasEnded);
	clockCard.classList.toggle("clock-card--finished", hasEnded);

	document.querySelector(".time-row").hidden = hasEnded;
	document.querySelector("#finishedMessage").hidden = !hasEnded;
	document.querySelector(".title").hidden = hasEnded || !showTitle.checked;
	document.querySelectorAll(".label").forEach((label) => {
		label.hidden = hasEnded || !showLabels.checked;
	});

	if (hasEnded) {
		clockAudio.pause();
		clockAudio.currentTime = 0;
		if (audioStartTimeoutId !== null) {
			window.clearTimeout(audioStartTimeoutId);
			audioStartTimeoutId = null;
		}
		return;
	}

	updateDigits(elements.months, months);
	updateDigits(elements.days, days);
	updateDigits(elements.hours, hours);
	updateDigits(elements.minutes, minutes);
	updateDigits(elements.seconds, seconds);
}

function startTicker() {
	let lastRenderedSecond = null;
	const tick = () => {
		const currentSecond = Math.floor(Date.now() / 1000);
		if (currentSecond !== lastRenderedSecond) {
			lastRenderedSecond = currentSecond;
			renderCountdown();
		}

		window.requestAnimationFrame(tick);
	};

	tick();
}

const viewSettings = document.getElementById("viewSettings");
const viewSettingsButton = document.getElementById("viewSettingsButton");
const closeViewSettings = document.getElementById("closeViewSettings");
const showTitle = document.getElementById("showTitle");
const showLabels = document.getElementById("showLabels");
const blackBackground = document.getElementById("blackBackground");
const clockSound = document.getElementById("clockSound");
const clockAudio = document.getElementById("clockAudio");
let audioStartTimeoutId = null;

function startClockAudio() {
	if (
		!clockSound.checked ||
		Date.now() >= EFFECTIVE_TARGET.getTime() ||
		!clockAudio.paused ||
		audioStartTimeoutId !== null
	) {
		return;
	}

	if (clockAudio.readyState < HTMLMediaElement.HAVE_FUTURE_DATA) {
		clockAudio.addEventListener("canplay", startClockAudio, { once: true });
		return;
	}

	const delay = 1000 - (Date.now() % 1000);
	audioStartTimeoutId = window.setTimeout(() => {
		audioStartTimeoutId = null;
		if (!clockSound.checked || Date.now() >= EFFECTIVE_TARGET.getTime() || !clockAudio.paused) {
			return;
		}

		clockAudio.currentTime = 0;
		clockAudio.play().catch((error) => {
			if (error.name !== "NotAllowedError") {
				console.error("No se pudo reproducir el sonido del reloj:", error);
			}
		});
	}, delay);
}

clockAudio.addEventListener("loadedmetadata", () => {
	const loopDuration = Math.round(clockAudio.duration);
	if (loopDuration > 0) {
		clockAudio.playbackRate = clockAudio.duration / loopDuration;
	}
});

function syncViewSettings() {
	document.body.classList.toggle("black-background", blackBackground.checked);
	const hasEnded = document.querySelector(".clock-card").classList.contains("clock-card--finished");
	document.querySelector(".title").hidden = hasEnded || !showTitle.checked;
	document.querySelectorAll(".label").forEach((label) => {
		label.hidden = hasEnded || !showLabels.checked;
	});
}

viewSettingsButton.addEventListener("click", () => {
	viewSettings.showModal();
	viewSettingsButton.setAttribute("aria-expanded", "true");
});

closeViewSettings.addEventListener("click", () => {
	viewSettings.close();
});

viewSettings.addEventListener("close", () => {
	viewSettingsButton.setAttribute("aria-expanded", "false");
});

[showTitle, showLabels, blackBackground].forEach((control) => {
	control.addEventListener("change", syncViewSettings);
});

clockSound.addEventListener("change", async () => {
	if (clockSound.checked) {
		startClockAudio();
		return;
	}

	clockAudio.pause();
	clockAudio.currentTime = 0;
	if (audioStartTimeoutId !== null) {
		window.clearTimeout(audioStartTimeoutId);
		audioStartTimeoutId = null;
	}
});

syncViewSettings();

startTicker();
startClockAudio();
document.addEventListener("pointerdown", startClockAudio);
document.addEventListener("visibilitychange", () => {
	if (!document.hidden) {
		renderCountdown();
		if (clockSound.checked) {
			startClockAudio();
		}
	}
});

// Credit panel toggle
document.addEventListener('DOMContentLoaded', () => {
	const creditToggle = document.getElementById('creditToggle');
	const pageCredit = document.getElementById('pageCredit');

 	if (!creditToggle || !pageCredit) return;

 	creditToggle.addEventListener('click', () => {
 		const isOpen = pageCredit.classList.toggle('page-credit--open');
 		pageCredit.hidden = !isOpen;
 		pageCredit.setAttribute('aria-hidden', String(!isOpen));
 		creditToggle.setAttribute('aria-expanded', String(isOpen));
 	});

 	// close when clicking outside
 	document.addEventListener('click', (e) => {
 		if (!isOpen()) return;
 		if (!pageCredit.contains(e.target) && e.target !== creditToggle) {
 			pageCredit.classList.remove('page-credit--open');
 			pageCredit.hidden = true;
 			pageCredit.setAttribute('aria-hidden', 'true');
 			creditToggle.setAttribute('aria-expanded', 'false');
 		}
 	});

 	function isOpen() {
 		return pageCredit.classList.contains('page-credit--open');
 	}
});
