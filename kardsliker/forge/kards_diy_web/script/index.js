const types =  ["步兵","坦克","炮兵","战斗机","轰炸机","指令","反制"];
const factions =  ["germany","britain","japan","soviet","usa","france","italy","poland","finland","anzac","neutral","china"];
const raritys =  ["普通","限定","特殊","精英","衍生"];
const sets =  ["基础","澳新风暴","国土阵线","海战","血与铁","秘密行动","冬季战争","战友","战区","世纪大战","军团","突破","忠诚"];

var cur_type = 0;
var cur_rarity = 0;
var cur_set = 0;
var cur_faction = 0;

//const CDN_URL = "";
const CDN_URL = "";

const rarity = document.getElementById("rarity");
const type = document.getElementById("type");
const faction = document.getElementById("faction");
const title_body = document.getElementById("title-body");
const type_board = document.getElementById("type-board");
const set = document.getElementById("set");
const body = document.getElementById("body");
const picture_input = document.getElementById("picture-input");
const picture = document.getElementById("picture");
const picture_img = document.getElementById("picture-img");
const b_text = document.getElementById("b-text");
const boldBtn = document.getElementById("boldBtn");
const IFSBtn = document.getElementById("IFSBtn");
const DFSBtn = document.getElementById("DFSBtn");
const TIFSBtn = document.getElementById("TIFSBtn");
const TDFSBtn = document.getElementById("TDFSBtn");
const opredit = document.getElementById("opredit");
const kredit = document.getElementById("kredit");
const K = document.getElementById("K");
const title = document.getElementById("title");
const attack = document.getElementById("attack");
const defense = document.getElementById("defense");
const EditButton = document.getElementById("EditButton");

function applyType()
{
	if (cur_type == 3 || cur_type == 4)
	{
		faction.src = "images/faction_flight/" + factions[cur_faction] + ".png";
	}
	else
	{
		faction.src = "images/faction/" + factions[cur_faction] + ".png";
	}
	if (cur_type === 6 || cur_type === 5)
	{
		body.src = CDN_URL + "images/body/底-指令反制.png";
		type_board.className = "type-board-order";
		picture.className = "picture-order";
		title.className = "title-order";
		b_text.className = "text-order";
		title.style.color = "#4e4e47";
		TIFSBtn.className = "BTBtn TIFSBtn-order";
		TDFSBtn.className = "BTBtn TDFSBtn-order";
		title_body.style.display = "none";
		opredit.style.display = "none";
		attack.style.display = "none";
		defense.style.display = "none";
	}
	else
	{
		if (cur_type === 0 || cur_type === 1)
		{
			body.src = CDN_URL + "images/body/底-单位.png";
		}
		else
		{
			body.src = CDN_URL + "images/body/底-特殊单位.png";
		}
		type_board.className = "type-board-unit";
		picture.className = "picture-unit";
		title.className = "title-unit";
		b_text.className = "text-unit";
		TIFSBtn.className = "BTBtn TIFSBtn-unit";
		TDFSBtn.className = "BTBtn TDFSBtn-unit";
		title_body.style.display = "block";
		opredit.style.display = "block";
		attack.style.display = "flex";
		defense.style.display = "flex";
		if (factions[cur_faction] === "finland")
		{
			title.style.color = "#393c3e";
		}
		else
		{
			title.style.color = "#bfc6b3";
		}
	}
	type.src = "images/type/" + types[cur_type] + ".png";
}

function onTypeClick()
{
	cur_type++;
	if (cur_type >= types.length) cur_type = 0;
	applyType();
}

function setTypeByName(value)
{
	var index = types.indexOf(value);
	if (index < 0) return;
	cur_type = index;
	applyType();
}

function applyRarity()
{
	rarity.src = "images/rarity/" + raritys[cur_rarity] + ".png";
}

function onRarityClick()
{
	cur_rarity++;
	if (cur_rarity >= raritys.length) cur_rarity = 0;
	applyRarity();
}

function setRarityByName(value)
{
	var index = raritys.indexOf(value);
	if (index < 0) return;
	cur_rarity = index;
	applyRarity();
}

function applySet()
{
	set.src = "images/set/" + sets[cur_set] + ".png";
}

function onSetClick()
{
	cur_set++;
	if (cur_set >= sets.length) cur_set = 0;
	applySet();
}

function setSetByName(value)
{
	var index = sets.indexOf(value);
	if (index < 0) return;
	cur_set = index;
	applySet();
}

function applyFaction()
{
	var bodycolor = '#000000'
	switch (factions[cur_faction])
	{
		case "germany":
			bodycolor = "#5e6965";
			break;
		case "britain":
			bodycolor = "#968d6f";
			break;
		case "japan":
			bodycolor = "#9c7e3f";
			break;
		case "soviet":
			bodycolor = "#645441";
			break;
		case "usa":
			bodycolor = "#656d50";
			break;
		case "france":
			bodycolor = "#505b7b";
			break;
		case "italy":
			bodycolor = "#686867";
			break;
		case "poland":
			bodycolor = "#686251";
			break;
		case "finland":
			bodycolor = "#babaab";
			break;
		case "anzac":
			bodycolor = "#785525";
			break;
		case "neutral":
			bodycolor = "#3b3c40";
			break;
		case "china":
			bodycolor = "#7a839f";
			break;
	}
	if (title.className === "title-unit")
	{
		if (factions[cur_faction] === "finland")
		{
			title.style.color = "#393c3e";
		}
		else
		{
			title.style.color = "#bfc6b3";
		}
	}
	title_body.style.backgroundColor = bodycolor;
	if (cur_type == 3 || cur_type == 4)
	{
		faction.src = "images/faction_flight/" + factions[cur_faction] + ".png";
	}
	else
	{
		faction.src = "images/faction/" + factions[cur_faction] + ".png";
	}
}

function onFactionClick()
{
	cur_faction++;
	if (cur_faction >= factions.length) cur_faction = 0;
	applyFaction();
}

function setFactionByName(value)
{
	var index = factions.indexOf(value);
	if (index < 0) return;
	cur_faction = index;
	applyFaction();
}

b_text.addEventListener('keydown', function(e) {
	// Ctrl+B 快捷键
	if (e.ctrlKey && e.key === 'b') {
		e.preventDefault();
		document.execCommand('bold', false, null);
	}
});

function onEditBClick()
{
	if (boldBtn.style.display === "none")
	{
		boldBtn.style.display = "flex";
		IFSBtn.style.display = "flex";
		DFSBtn.style.display = "flex";
		TIFSBtn.style.display = "flex";
		TDFSBtn.style.display = "flex";
		EditButton.innerText = "隐藏编辑按钮";
		
	}
	else
	{
		boldBtn.style.display = "none";
		IFSBtn.style.display = "none";
		DFSBtn.style.display = "none";
		TIFSBtn.style.display = "none";
		TDFSBtn.style.display = "none";
		EditButton.innerText = "显示编辑按钮";
	}
}

function BoldText()
{
	document.execCommand('bold', false, null);
	updateBoldState();
}

function updateBoldState()
{
	try
	{
		boldBtn.classList.toggle('bold-active', document.queryCommandState('bold'));
	}
	catch (error)
	{
		boldBtn.classList.remove('bold-active');
	}
}

document.addEventListener('selectionchange', updateBoldState);

const nudgeOffsets = {
	title: { x: 0, y: 0 },
	'b-text': { x: 0, y: 0 },
};

function applyNudge(id)
{
	const element = document.getElementById(id);
	const offset = nudgeOffsets[id];
	if (!element || !offset) return;
	element.style.transform = `translate(${offset.x}px, ${offset.y}px)`;
}

function nudgeElement(id, dx, dy)
{
	if (!nudgeOffsets[id]) return;
	if (id === 'title') {
		nudgeOffsets[id].x += dx * 2;
		nudgeOffsets[id].y += dy * 2;
	} else {
		nudgeOffsets[id].x += dx * 2;
		nudgeOffsets[id].y += dy * 2;
	}
	applyNudge(id);
}

function resetNudge()
{
	for (const id of Object.keys(nudgeOffsets)) {
		nudgeOffsets[id].x = 0;
		nudgeOffsets[id].y = 0;
		applyNudge(id);
	}
}

function onKreditInput()
{
	if (/\D/.test(kredit.innerText))
	{
		if (kredit.innerText !== '\n' && kredit.innerText !== '') kredit.innerText = "";
	}
	else
	{
		if (parseInt(kredit.innerText) >= 100)
		{
			kredit.innerText = "99";
		}
		else if (parseInt(kredit.innerText) >= 10)
		{
			K.className = "K-2";
			opredit.className = "opredit-2";
			kredit.style.fontSize = "50px";
			kredit.style.letterSpacing = "-5px";
		}
		else
		{
			K.className = "K-1";
			opredit.className = "opredit-1";
			kredit.style.fontSize = "76px";
			kredit.style.letterSpacing = "normal";
		}
	}
}

function onOpeditInput()
{
	if (/\D/.test(opredit.innerText))
	{
		if (opredit.innerText !== '\n' && opredit.innerText !== '') opredit.innerText = "";
	}
	else
	{
		if (parseInt(opredit.innerText) >= 10)
		{
			opredit.innerText = "9";
		}
	}
}

function onAttackInput()
{
	if (/\D/.test(attack.innerText))
	{
		if (attack.innerText !== '\n' && attack.innerText !== '') attack.innerText = "";
	}
	else
	{
		if (parseInt(attack.innerText) >= 100)
		{
			attack.innerText = "99";
		}
		else if (parseInt(attack.innerText) >= 10)
		{
			attack.className = "attack-2";
		}
		else
		{
			attack.className = "attack-1";
		}
	}
}

function onDefenseInput()
{
	if (/\D/.test(defense.innerText))
	{
		if (defense.innerText !== '\n' && defense.innerText !== '') defense.innerText = "";
	}
	else
	{
		if (parseInt(defense.innerText) >= 100)
		{
			defense.innerText = "99";
		}
		else if (parseInt(defense.innerText) >= 10)
		{
			defense.className = "defense-2";
		}
		else
		{
			defense.className = "defense-1";
		}
	}
}

b_text.style.fontSize = "30px";
title.style.fontSize = "50px";

function increaseBTextFontSize()
{
	b_text.style.fontSize = parseInt(b_text.style.fontSize.replace("px","")) + 1 + "px";
}

function decreaseBTextFontSize()
{
	if (parseInt(b_text.style.fontSize.replace("px","")) > 1) b_text.style.fontSize = parseInt(b_text.style.fontSize.replace("px","")) - 1 + "px";
}

function increaseTitleFontSize()
{
	title.style.fontSize = parseInt(title.style.fontSize.replace("px","")) + 1 + "px";
}

function decreaseTitleFontSize()
{
	if (parseInt(title.style.fontSize.replace("px","")) > 1) title.style.fontSize = parseInt(title.style.fontSize.replace("px","")) - 1 + "px";
}

function downloadCardImage(imgData, name)
{
	var blob = dataURLtoBlob(imgData);
	var objurl = URL.createObjectURL(blob);
	var link = document.createElement("a");
	link.download = name + ".png";
	link.href = objurl;
	link.click();
	setTimeout(function () { URL.revokeObjectURL(objurl); }, 1000);
}

function onSaveBClick()
{
	showTemporaryMessage("正在导出卡图，请稍后......");
	var cardName = (title.innerText || "卡图").trim().replace(/[\\/:*?"<>|]/g, "_") || "卡图";
	html2canvas(main,{useCORS:true, backgroundColor: null}).then(canvas => {
		if (window.confirm("是否进行模糊处理（若进行模糊处理，可以抗锯齿，更接近原版，但会损失一些清晰度）？")) StackBlur.canvasRGB(canvas, 0, 0, canvas.width, canvas.height, 1);
		var imgData = canvas.toDataURL("image/png");
		fetch("/api/forge/export", {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ data: imgData, name: cardName + ".png" })
		})
			.then(response => response.json().then(data => ({ ok: response.ok, data: data })))
			.then(result => {
				if (result.data && result.data.ok) {
					showTemporaryMessage("卡图已保存到 " + result.data.path);
					return;
				}
				if (result.data && result.data.error === "已取消保存") {
					showTemporaryMessage("已取消导出");
					return;
				}
				downloadCardImage(imgData, cardName);
				showTemporaryMessage("服务端保存失败，已改为浏览器下载");
			})
			.catch(() => {
				downloadCardImage(imgData, cardName);
				showTemporaryMessage("已改为浏览器下载，请查看下载目录");
			});
	});
}

function dataURLtoBlob(dataurl) {
	var arr = dataurl.split(','), mime = arr[0].match(/:(.*?);/)[1],
	bstr = atob(arr[1]), n = bstr.length, u8arr = new Uint8Array(n);
	while(n--){
		u8arr[n] = bstr.charCodeAt(n);
	}
	return new Blob([u8arr], {type:mime});
}