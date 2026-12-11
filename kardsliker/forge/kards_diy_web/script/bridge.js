/* 卡面同步桥：父页面通过 kardsForgeApply 把表单数据写到卡面。 */
(function () {
	"use strict";

	var currentImage = "";
	var currentType = "";
	var currentFaction = "";
	var currentRarity = "";

	var TYPE_NAMES = {
		infantry: "步兵",
		tank: "坦克",
		artillery: "炮兵",
		fighter: "战斗机",
		bomber: "轰炸机",
		order: "指令",
		countermeasure: "反制"
	};
	var RARITY_NAMES = {
		standard: "普通",
		limited: "限定",
		special: "特殊",
		elite: "精英",
		none: "衍生"
	};

	function textOf(id) {
		var element = document.getElementById(id);
		return element ? element : null;
	}

	function setNumber(id, value, handler, allowEmpty) {
		var element = textOf(id);
		if (!element) return;
		var text = value === null || value === undefined || value === "" ? "" : String(value);
		if (!allowEmpty && text === "") text = "0";
		if (element.innerText === text) return;
		element.innerText = text;
		if (typeof window[handler] === "function") window[handler]();
	}

	function setPlainText(id, value) {
		var element = textOf(id);
		if (!element) return;
		var text = value === null || value === undefined ? "" : String(value);
		if (element.innerText !== text) element.innerText = text;
	}

	function escapeHtml(text) {
		return String(text)
			.replace(/&/g, "&amp;")
			.replace(/</g, "&lt;")
			.replace(/>/g, "&gt;");
	}

	function renderCardText(value) {
		var text = value === null || value === undefined ? "" : String(value);
		var escaped = escapeHtml(text).replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
		return escaped.replace(/\n/g, "<br>");
	}

	function setRichText(id, value) {
		var element = textOf(id);
		if (!element) return;
		var html = renderCardText(value);
		if (element.innerHTML !== html) element.innerHTML = html;
	}

	function setImage(url) {
		var image = textOf("picture-img");
		if (!image) return;
		var target = url || "";
		if (target === currentImage) return;
		currentImage = target;
		if (!target) {
			image.removeAttribute("src");
			image.style.display = "none";
			return;
		}
		image.style.display = "block";
		image.onerror = function () {
			image.style.display = "none";
		};
		image.onload = function () {
			if (typeof window.kardsForgeResetImage === "function") window.kardsForgeResetImage();
		};
		image.src = target;
	}

	function apply(data) {
		if (!data) return;
		if (typeof data.type === "string" && data.type !== currentType && typeof window.setTypeByName === "function") {
			currentType = data.type;
			window.setTypeByName(TYPE_NAMES[data.type] || data.type);
		}
		if (typeof data.faction === "string" && data.faction !== currentFaction && typeof window.setFactionByName === "function") {
			currentFaction = data.faction;
			window.setFactionByName(data.faction);
		}
		if (typeof data.rarity === "string" && data.rarity !== currentRarity && typeof window.setRarityByName === "function") {
			currentRarity = data.rarity;
			window.setRarityByName(RARITY_NAMES[data.rarity] || data.rarity);
		}
		if (typeof data.set === "string" && typeof window.setSetByName === "function") {
			window.setSetByName(data.set);
		}
		setPlainText("title", data.name);
		setRichText("b-text", data.text);
		setNumber("kredit", data.cost, "onKreditInput", true);
		setNumber("opredit", data.operation_cost, "onOpeditInput", true);
		setNumber("attack", data.at, "onAttackInput", true);
		setNumber("defense", data.df, "onDefenseInput", true);
		if (data.image !== undefined) setImage(data.image);
	}

	window.kardsForgeApply = apply;
	window.kardsForgeSetImage = setImage;
	window.kardsForgeReady = true;

	function fitForge() {
		var scale = Math.min(window.innerWidth / 560, window.innerHeight / 780, 1);
		document.body.style.zoom = String(Math.max(scale, 0.4));
	}

	window.kardsForgeFit = fitForge;
	window.addEventListener("resize", fitForge);
	fitForge();
})();
