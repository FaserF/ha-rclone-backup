// node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: ee, getOwnPropertySymbols: te, getPrototypeOf: ne } = Object, f = globalThis, re = f.trustedTypes, ie = re ? re.emptyScript : "", ae = f.reactiveElementPolyfillSupport, p = (e, t) => e, m = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? ie : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, h = (e, t) => !l(e, t), oe = {
	attribute: !0,
	type: String,
	converter: m,
	reflect: !1,
	useDefault: !1,
	hasChanged: h
};
Symbol.metadata ??= Symbol("metadata"), f.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var g = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = oe) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? oe;
	}
	static _$Ei() {
		if (this.hasOwnProperty(p("elementProperties"))) return;
		let e = ne(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(p("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(p("properties"))) {
			let e = this.properties, t = [...ee(e), ...te(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? m : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? m : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? h)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			(e = this.shouldUpdate(t)) ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
g.elementStyles = [], g.shadowRootOptions = { mode: "open" }, g[p("elementProperties")] = /* @__PURE__ */ new Map(), g[p("finalized")] = /* @__PURE__ */ new Map(), ae?.({ ReactiveElement: g }), (f.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var _ = globalThis, se = (e) => e, v = _.trustedTypes, y = v ? v.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, b = "$lit$", x = `lit$${Math.random().toFixed(9).slice(2)}$`, S = "?" + x, ce = `<${S}>`, C = document, w = () => C.createComment(""), T = (e) => e === null || typeof e != "object" && typeof e != "function", E = Array.isArray, le = (e) => E(e) || typeof e?.[Symbol.iterator] == "function", D = "[ 	\n\f\r]", O = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, ue = /-->/g, de = />/g, k = RegExp(`>|${D}(?:([^\\s"'>=/]+)(${D}*=${D}*(?:[^ 	
\r"'\`<>=]|("|')|))|$)`, "g"), A = /'/g, j = /"/g, et = /^(?:script|style|textarea|title)$/i, tt = (e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}), M = tt(1), N = tt(2), P = Symbol.for("lit-noChange"), F = Symbol.for("lit-nothing"), I = /* @__PURE__ */ new WeakMap(), L = C.createTreeWalker(C, 129);
function R(e, t) {
	if (!E(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return y === void 0 ? t : y.createHTML(t);
}
var nt = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = O;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, (c = o.exec(n)) !== null);) u = o.lastIndex, o === O ? c[1] === "!--" ? o = ue : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = k) : (et.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = k) : o = de : o === k ? c[0] === ">" ? (o = i ?? O, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? k : c[3] === "\"" ? j : A) : o === j || o === A ? o = k : o === ue || o === de ? o = O : (o = k, i = void 0);
		let d = o === k && e[t + 1].startsWith("/>") ? " " : "";
		a += o === O ? n + ce : l >= 0 ? (r.push(s), n.slice(0, l) + b + n.slice(l) + x + d) : n + x + (l === -2 ? t : d);
	}
	return [R(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, z = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = nt(t, n);
		if (this.el = e.createElement(l, r), L.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = L.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(b)) {
					let t = u[o++], n = i.getAttribute(e).split(x), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? it : r[1] === "?" ? at : r[1] === "@" ? ot : H
					}), i.removeAttribute(e);
				} else e.startsWith(x) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (et.test(i.tagName)) {
					let e = i.textContent.split(x), t = e.length - 1;
					if (t > 0) {
						i.textContent = v ? v.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], w()), L.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], w());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === S) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(x, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += x.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = C.createElement("template");
		return n.innerHTML = e, n;
	}
};
function B(e, t, n = e, r) {
	if (t === P) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = T(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e))._$AT(e, n, r), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = B(e, i._$AS(e, t.values), i, r)), t;
}
var rt = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? C).importNode(t, !0);
		L.currentNode = r;
		let i = L.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new V(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new st(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = L.nextNode(), a++);
		}
		return L.currentNode = C, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, V = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = F, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = B(this, e, t), T(e) ? e === F || e == null || e === "" ? (this._$AH !== F && this._$AR(), this._$AH = F) : e !== this._$AH && e !== P && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? le(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== F && T(this._$AH) ? this._$AA.nextSibling.data = e : this.T(C.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = z.createElement(R(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new rt(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = I.get(e.strings);
		return t === void 0 && I.set(e.strings, t = new z(e)), t;
	}
	k(t) {
		E(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(w()), this.O(w()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = se(e).nextSibling;
			se(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, H = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = F, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = F;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = B(this, e, t, 0), (a = !T(e) || e !== this._$AH && e !== P) && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) (s = B(this, r[n + o], t, o)) === P && (s = this._$AH[o]), a ||= !T(s) || s !== this._$AH[o], s === F ? e = F : e !== F && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === F ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, it = class extends H {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === F ? void 0 : e;
	}
}, at = class extends H {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== F);
	}
}, ot = class extends H {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = B(this, e, t, 0) ?? F) === P) return;
		let n = this._$AH, r = e === F && n !== F || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== F && (n === F || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, st = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		B(this, e);
	}
};
(0, _.litHtmlPolyfillSupport)?.(z, V), (_.litHtmlVersions ??= []).push("3.3.3");
var ct = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new V(t.insertBefore(w(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, U = globalThis, W = class extends g {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = ct(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return P;
	}
};
W._$litElement$ = !0, W.finalized = !0, U.litElementHydrateSupport?.({ LitElement: W }), (0, U.litElementPolyfillSupport)?.({ LitElement: W }), (U.litElementVersions ??= []).push("4.2.2");
// node_modules/@lit/reactive-element/decorators/custom-element.js
var lt = (e) => (t, n) => {
	n === void 0 ? customElements.define(e, t) : n.addInitializer(() => {
		customElements.define(e, t);
	});
}, ut = {
	attribute: !0,
	type: String,
	converter: m,
	reflect: !1,
	hasChanged: h
}, dt = (e = ut, t, n) => {
	let { kind: r, metadata: i } = n, a = globalThis.litPropertyMetadata.get(i);
	if (a === void 0 && globalThis.litPropertyMetadata.set(i, a = /* @__PURE__ */ new Map()), r === "setter" && ((e = Object.create(e)).wrapped = !0), a.set(n.name, e), r === "accessor") {
		let { name: r } = n;
		return {
			set(n) {
				let i = t.get.call(this);
				t.set.call(this, n), this.requestUpdate(r, i, e, !0, n);
			},
			init(t) {
				return t !== void 0 && this.C(r, void 0, e, t), t;
			}
		};
	}
	if (r === "setter") {
		let { name: r } = n;
		return function(n) {
			let i = this[r];
			t.call(this, n), this.requestUpdate(r, i, e, !0, n);
		};
	}
	throw Error("Unsupported decorator location: " + r);
};
function G(e) {
	return (t, n) => typeof n == "object" ? dt(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// node_modules/@lit/reactive-element/decorators/state.js
function K(e) {
	return G({
		...e,
		state: !0,
		attribute: !1
	});
}
// \0virtual:ha-repo-meta
var q = {
	name: "Rclone Backup",
	domain: "rclone_backup",
	version: "0.2.3",
	githubRepo: "FaserF/ha-rclone-backup",
	documentation: "https://github.com/FaserF/ha-rclone-backup",
	issueTracker: "https://github.com/FaserF/ha-rclone-backup/issues",
	codeowners: ["@FaserF"],
	license: "MIT",
	credits: [],
	readmeSections: [
		{
			id: "overview",
			title: "Overview",
			html: "<p><a href=\"https://github.com/FaserF/ha-rclone-backup/actions/workflows/ci.yml/badge.svg\" target=\"_blank\" rel=\"noopener noreferrer\">![CI</a>](https://github.com/FaserF/ha-rclone-backup/actions/workflows/ci.yml)</p>\n<p><a href=\"https://img.shields.io/github/v/release/FaserF/ha-rclone-backup?style=flat-square\" target=\"_blank\" rel=\"noopener noreferrer\">![GitHub Release</a>](https://github.com/FaserF/ha-rclone-backup/releases)</p>\n<p><a href=\"https://img.shields.io/github/license/FaserF/ha-rclone-backup.svg?style=flat-square\" target=\"_blank\" rel=\"noopener noreferrer\">![License</a>](LICENSE)</p>\n<p><a href=\"https://img.shields.io/badge/managed_by-Hermes_Fleet_AI-blue.svg\" target=\"_blank\" rel=\"noopener noreferrer\">![Hermes Agent</a>](https://github.com/apps/faserf-hermes-agent)</p>"
		},
		{
			id: "quick-links",
			title: "🧭 Quick Links",
			html: "<p>| | | | |</p>\n<p>| :--- | :--- | :--- | :--- |</p>\n<p>| <a href=\"https://github.com/FaserF/ha-rclone-backup\" target=\"_blank\" rel=\"noopener noreferrer\">📖 Repository</a> | [✨ Features](#-features) | [📦 Installation](#-installation) | <a href=\"https://github.com/FaserF/ha-rclone-backup/issues\" target=\"_blank\" rel=\"noopener noreferrer\">🐛 Issues</a> |</p>\n<p>| [🛡️ Security](SECURITY.md) | [🤝 Contributing](#-contributing) | [❤️ Support](#-support-this-project) | [📄 License](#-license) |</p>\n<p>Home Assistant custom integration providing a native <strong>Backup Agent</strong> backed by <strong>Rclone WebDAV</strong> with <strong>Rclone RC JSON API</strong> quota and health monitoring.</p>"
		},
		{
			id: "features",
			title: "Features",
			html: "<ul>\n<li><strong>Home Assistant Backup Agent (<code>rclone_backup</code>):</strong> Streaming upload (<code>on_progress</code>), metadata sidecar (<code>.metadata.json</code>), listing, streaming restore download, and deletion over authenticated WebDAV.</li>\n<li><strong>Encrypted Cloud Pool Compatibility:</strong> Designed for <code>rclone serve webdav &lt;remote&gt;: --rc</code> (including <code>crypt</code> remotes such as <code>cloud_pool_crypt:</code>), automatically creating missing target subdirectories via <code>MKCOL</code>.</li>\n<li><strong>Storage Quota &amp; Status Sensors:</strong></li>\n</ul>\n<p>  - <code>sensor.&lt;name&gt;_pool_status</code>: Primary status (<code>connected</code>, <code>low_space</code>, <code>unavailable</code>) with rich attributes (<code>storage_total_bytes</code>, <code>storage_used_bytes</code>, <code>storage_free_bytes</code>, <code>storage_trashed_bytes</code>, <code>storage_free_percent</code>, <code>backups_count</code>, <code>backups_size_bytes</code>, <code>latest_backup_name</code>, <code>latest_backup_date</code>, <code>rclone_version</code>, <code>backup_path</code>).</p>\n<p>  - <code>sensor.&lt;name&gt;_storage_capacity</code>, <code>storage_used</code>, <code>storage_free</code>, <code>storage_trashed</code>, <code>storage_free_percentage</code> (<code>DATA_SIZE</code> / <code>%</code> diagnostic sensors).</p>\n<p>  - <code>sensor.&lt;name&gt;_backups_total_size</code> and <code>backups_count</code>.</p>\n<p>  - <code>binary_sensor.&lt;name&gt;_connection</code> and <code>low_storage_space</code> + <code>button.&lt;name&gt;_refresh_status</code>.</p>\n<ul>\n<li><strong>Repairs &amp; Diagnostics:</strong> Automatic HA Repair issues for unreachable/auth failures and low remaining pool space, plus redacted diagnostics and <code>rclone_backup.refresh</code> service.</li>\n<li><strong>Encrypted HA Folder Sync (<code>/media/rclone</code>):</strong> Pure-Python bidirectional/scheduled sync between a local Home Assistant folder (<code>/media</code>, <code>/share</code>, or <code>/config</code>) and a dedicated subfolder on your WebDAV/Google Drive pool, with optional client-side AES-256-GCM encryption and filename obfuscation.</li>\n<li><strong>Central <code>rclone.conf</code> Synchronization:</strong> Pulls your <code>rclone.conf</code> from your primary server (e.g. Oracle VM via Rclone RC <code>/config/dump</code> or authenticated HTTPS/WebDAV URL), compares SHA-256 hashes, and writes atomically to <code>/share/rclone/rclone.conf</code>.</li>\n<li><strong>NGINX Stream Gateway Auto-Discovery &amp; Media Source:</strong> Automatically discovers the <code>hassio-addons/nginx</code> Stream Gateway via Home Assistant Supervisor (<code>hassio</code>) and exposes <code>media-source://rclone_backup</code> for zero-copy streaming and optional live transcoding.</li>\n<li><strong>Full Flow Coverage:</strong> User config flow, Supervisor discovery flow, reauthentication flow, reconfiguration flow, and options flow (<code>scan_interval</code>, <code>low_space_threshold</code>, folder sync, config sync, stream gateway).</li>\n</ul>"
		},
		{
			id: "supported-targets",
			title: "Supported Targets",
			html: "<ul>\n<li>Any Rclone instance launched with <code>rclone serve webdav &lt;remote&gt;: --user ... --pass ... --rc ...</code> (optionally reverse-proxied over TLS).</li>\n<li>Generic WebDAV servers (disable <strong>Enable Rclone RC Quota &amp; Version API</strong> during setup to skip RC quota polling).</li>\n</ul>"
		},
		{
			id: "installation",
			title: "Installation",
			html: "<h4>Home Assistant Marketplace (fka HACS) (Custom Repository)</h4>\n<p>1. Add <code>https://github.com/FaserF/ha-rclone-backup</code> as a custom integration repository in Home Assistant Marketplace (fka HACS).</p>\n<p>2. Install <strong>Rclone Backup</strong> and restart Home Assistant.</p>\n<p>3. Add <strong>Rclone Backup</strong> under <strong>Settings -&gt; Devices &amp; Services -&gt; Add Integration</strong>.</p>\n<h4>Manual</h4>\n<p>Copy <code>custom_components/rclone_backup</code> to <code>/config/custom_components/rclone_backup</code> and restart Home Assistant.</p>"
		},
		{
			id: "configuration-parameters",
			title: "Configuration Parameters",
			html: "<p>| Parameter | Default | Description |</p>\n<p>|---|---|---|</p>\n<p>| <code>name</code> | <code>Rclone Backup</code> | Integration entry and device name. |</p>\n<p>| <code>url</code> | — | Base HTTP/HTTPS URL serving WebDAV (and RC if enabled). |</p>\n<p>| <code>username</code> / <code>password</code> | <code>&quot;&quot;</code> | HTTP Basic Auth credentials. |</p>\n<p>| <code>backup_path</code> | <code>/backups/homeassistant</code> | Subfolder in the WebDAV root where HA stores <code>.tar</code> and <code>.metadata.json</code> files. |</p>\n<p>| <code>rc_enabled</code> | <code>true</code> | Poll Rclone RC <code>/operations/about</code> and <code>/core/version</code>. |</p>\n<p>| <code>rc_path</code> | <code>/rc</code> | URL path prefix routed to Rclone RC. |</p>\n<p>| <code>verify_ssl</code> | <code>true</code> | Validate TLS certificates. |</p>\n<p>| <code>folder_sync_enabled</code> | <code>false</code> | Enable scheduled/bidirectional sync for a local HA folder. |</p>\n<p>| <code>local_sync_path</code> | <code>/media/rclone</code> | Local HA folder (<code>/media/...</code>, <code>/share/...</code>, <code>/config/...</code>). |</p>\n<p>| <code>remote_sync_path</code> | <code>/homeassistant/data</code> | Dedicated subfolder in the WebDAV pool for synced HA data. |</p>\n<p>| <code>sync_direction</code> | <code>bidirectional</code> | <code>bidirectional</code>, <code>upload_only</code>, or <code>download_only</code>. |</p>\n<p>| <code>client_encryption_enabled</code> | <code>false</code> | Encrypt files &amp; filenames client-side with AES-256-GCM before upload. |</p>\n<p>| <code>config_sync_enabled</code> | <code>false</code> | Enable central <code>rclone.conf</code> synchronization from the main server. |</p>\n<p>| <code>config_sync_source</code> | <code>rc</code> | <code>rc</code> (Rclone RC <code>/config/dump</code>) or <code>url</code> (authenticated HTTPS/WebDAV URL). |</p>\n<p>| <code>config_target_path</code> | <code>/share/rclone/rclone.conf</code> | Target path in HA (shared with the NGINX add-on). |</p>\n<p>| <code>stream_gateway_url</code> | *(auto)* | Auto-discovered NGINX Stream Gateway URL (<code>http://&lt;addon&gt;:8097</code>). |</p>"
		},
		{
			id: "encrypted-folder-mapping-recommended-use-cases",
			title: "Encrypted Folder Mapping: Recommended Use Cases",
			html: "<ul>\n<li><strong>Camera &amp; Frigate Recordings (<code>/media/rclone/cameras</code>):</strong> Automatically back up and encrypt security snapshots or NVR clips off-site into a dedicated Google Drive pool folder.</li>\n<li><strong>Persistent HA Packages, Dashboards &amp; Secrets Archive (<code>/share/rclone</code>):</strong> Keep versioned copies of custom Lovelace dashboards, Node-RED flows, or ESPHome configs encrypted in the cloud independent of full HA snapshots.</li>\n<li><strong>Media Source &amp; TTS Asset Sharing:</strong> Sync audio announcements, custom sound effects, or media libraries into <code>/media/rclone</code> and play them directly via <code>media-source://rclone_backup</code> (or stream via the linked NGINX Stream Gateway).</li>\n<li><strong>Zero-Trust Unencrypted Remotes:</strong> Enable <strong>Client-Side AES-GCM Encryption</strong> when pointing to a standard WebDAV/Nextcloud/GDrive remote that does not already have an Rclone <code>crypt</code> layer.</li>\n</ul>"
		},
		{
			id: "central-rclone-conf-sync-nginx-add-on-integration",
			title: "Central `rclone.conf` Sync & NGINX Add-on Integration",
			html: "<p>1. Enable <strong>Central <code>rclone.conf</code> Sync</strong> in <strong>Settings -&gt; Devices &amp; Services -&gt; Rclone Backup -&gt; Configure</strong> (defaults to pulling <code>/config/dump</code> from your primary Oracle VM Rclone RC API and writing <code>/share/rclone/rclone.conf</code>).</p>\n<p>2. Install/enable the <strong>NGINX</strong> add-on with <code>stream_gateway.enabled: true</code> and <code>rclone_config: /share/rclone/rclone.conf</code>.</p>\n<p>3. Supervisor Auto-Discovery automatically links the NGINX Stream Gateway (<code>:8097</code> and optional <code>/transcode</code>) to <strong>Rclone Backup</strong>, exposing <code>sensor.&lt;name&gt;_nginx_stream_gateway</code> and <code>media-source://rclone_backup</code>.</p>\n<p>4. Trigger manual syncs anytime via <code>button.&lt;name&gt;_sync_folder_now</code>, <code>button.&lt;name&gt;_sync_config_now</code>, or services <code>rclone_backup.sync_folder</code> and <code>rclone_backup.sync_config</code>.</p>"
		},
		{
			id: "data-updates-retention",
			title: "Data Updates & Retention",
			html: "<ul>\n<li>Coordinator polls every <code>300s</code> (configurable via Options: <code>60–3600s</code>).</li>\n<li>Low-space repair issue triggers below <code>10%</code> free pool space (configurable: <code>0–50%</code>, <code>0</code> disables).</li>\n<li>Backup retention is managed directly by Home Assistant's built-in Backup Scheduler.</li>\n</ul>"
		},
		{
			id: "cloud-drive-web-ui-soft-trash",
			title: "Cloud Drive Web UI & Soft-Trash",
			html: "<ul>\n<li><strong>Native Sidebar Panel (<code>Cloud Drive</code>)</strong>: Enabled by default (<code>panel_enabled: true</code>, <code>panel_title</code>, <code>panel_icon</code> configurable via Integration Options) for Home Assistant administrators (<code>require_admin=True</code>).</li>\n<li><strong>Full Remote Browser</strong>: Browse folders and files across the entire configured remote, search recursively (Rclone RC with WebDAV fallback), upload via file picker or drag-and-drop, create folders, rename/move items, multi-select bulk download/delete, and preview images, PDFs, videos, audio, and text/code inline via short-lived signed URLs.</li>\n<li><strong>Soft-Trash &amp; <code>backup_path</code> Guard</strong>: Deleted items move to <code>trash_path</code> (<code>/.trash</code> by default when <code>trash_enabled: true</code>) with <code>.meta/&lt;id&gt;.json</code> restore metadata so they can be restored or permanently purged later. Deleting or moving items inside <code>backup_path</code> requires explicit confirmation in the UI/API.</li>\n<li><strong>Supervisor Network Storage Auto-Reload</strong>: Set <code>supervisor_mount_name</code> in Integration Options to automatically reload an HA Supervisor CIFS/NFS network storage mount (e.g. a mount backed by an external FUSE/SMB bridge) on Home Assistant startup when available.</li>\n</ul>"
		},
		{
			id: "troubleshooting",
			title: "Troubleshooting",
			html: "<ul>\n<li><strong>Auth failure (<code>invalid_auth</code>):</strong> Reauthenticate cleanly via the Repair / Integration Reauth flow.</li>\n<li><strong>Generic WebDAV without RC:</strong> Uncheck <strong>Enable Rclone RC Quota &amp; Version API</strong> or verify your reverse proxy forwards <code>/rc/</code> to <code>rclone --rc-addr</code>.</li>\n<li><strong>Known Limitations:</strong> Rclone RC storage quota metrics require Rclone <code>serve webdav ... --rc</code>. Remote listing reads <code>.metadata.json</code> sidecar files created by Home Assistant.</li>\n</ul>"
		},
		{
			id: "removal",
			title: "Removal",
			html: "<p>1. Delete the <strong>Rclone Backup</strong> entry under <strong>Settings -&gt; Devices &amp; Services</strong>.</p>\n<p>2. Uninstall via Home Assistant Marketplace (fka HACS) or delete <code>/config/custom_components/rclone_backup</code> and restart Home Assistant.</p>"
		},
		{
			id: "installation",
			title: "📦 Installation",
			html: "<h4>Home Assistant Marketplace (fka HACS) (Recommended)</h4>\n<p>1. Open <strong>Home Assistant Marketplace</strong> (or <strong>HACS</strong>) in Home Assistant.</p>\n<p>2. Search for <strong>ha-rclone-backup</strong> (or add <code>https://github.com/FaserF/ha-rclone-backup</code> as a custom repository).</p>\n<p>3. Download the integration and restart Home Assistant.</p>\n<p>4. Add the integration via <strong>Settings → Devices &amp; Services → Add Integration</strong> (<code>ha-rclone-backup</code>).</p>"
		},
		{
			id: "support-this-project",
			title: "❤️ Support This Project",
			html: "<p>&gt; I maintain this project in my <strong>free time</strong> — bug hunting, new features, and testing on real hardware. Every donation helps keep open-source projects independent and 100% free.</p>\n<p>&lt;div align=&quot;center&quot;&gt;</p>\n<p><a href=\"https://img.shields.io/badge/Sponsor%20on-GitHub-%23EA4AAA?style=for-the-badge&amp;logo=github-sponsors&amp;logoColor=white\" target=\"_blank\" rel=\"noopener noreferrer\">![GitHub Sponsors</a>](https://github.com/sponsors/FaserF)&amp;nbsp;&amp;nbsp;</p>\n<p><a href=\"https://img.shields.io/badge/Donate%20via-PayPal-%2300457C?style=for-the-badge&amp;logo=paypal&amp;logoColor=white\" target=\"_blank\" rel=\"noopener noreferrer\">![PayPal</a>](https://paypal.me/FaserF)</p>\n<p>&lt;/div&gt;</p>"
		},
		{
			id: "autonomous-agent-commands",
			title: "🤖 Autonomous Agent Commands",
			html: "<p>Interact with <code>faserf-hermes-agent[bot]</code> in issues and pull requests:</p>\n<ul>\n<li><code>@faserf-hermes-agent review</code> — Request an on-demand automated code review.</li>\n<li><code>@faserf-hermes-agent resolve</code> — Request autonomous investigation and bugfix PR generation.</li>\n<li><code>@faserf-hermes-agent help</code> — Display supported commands and capabilities.</li>\n</ul>"
		},
		{
			id: "contributing",
			title: "🤝 Contributing",
			html: "<p>Contributions, issues, and feature requests are welcome via the <a href=\"https://github.com/FaserF/ha-rclone-backup/issues\" target=\"_blank\" rel=\"noopener noreferrer\">issues page</a>.</p>"
		},
		{
			id: "license",
			title: "📄 License",
			html: "<p>Distributed under the [MIT License](LICENSE).</p>"
		}
	]
}, en = [
	{
		id: "glass",
		label: "FaserF Glass"
	},
	{
		id: "oled",
		label: "OLED Dark"
	},
	{
		id: "minimal",
		label: "Minimal"
	}
], tn = "faserf_ui_theme";
function nn() {
	try {
		let e = globalThis.localStorage?.getItem(tn);
		if (e === "oled" || e === "minimal" || e === "glass") return e;
	} catch {}
	return "glass";
}
var rn = o`
  :host {
    --ha-ui-spring: var(--faserf-spring, cubic-bezier(0.22, 1, 0.36, 1));
    --ha-ui-spring-fast: var(--faserf-spring-fast, 180ms cubic-bezier(0.22, 1, 0.36, 1));
    --ha-ui-spring-slow: var(--faserf-spring-slow, 320ms cubic-bezier(0.19, 1, 0.22, 1));

    --ha-ui-glass-bg: var(
      --faserf-glass-bg,
      color-mix(in srgb, var(--ha-card-background, var(--card-background-color, #1c1c1c)) 76%, transparent)
    );
    --ha-ui-glass-elevated: var(
      --faserf-glass-elevated,
      color-mix(in srgb, var(--ha-card-background, var(--card-background-color, #1c1c1c)) 88%, transparent)
    );
    --ha-ui-glass-border: var(
      --faserf-glass-border,
      color-mix(in srgb, var(--primary-text-color, #ffffff) 11%, transparent)
    );
    --ha-ui-glass-highlight: var(
      --faserf-glass-highlight,
      inset 0 1px 0 color-mix(in srgb, var(--primary-text-color, #ffffff) 8%, transparent)
    );
    --ha-ui-glass-blur: var(--faserf-glass-blur, blur(26px) saturate(170%));
    --ha-ui-shadow-soft: var(--faserf-shadow-soft, 0 8px 28px rgba(0, 0, 0, 0.14));
    --ha-ui-shadow-float: var(--faserf-shadow-float, 0 14px 36px rgba(0, 0, 0, 0.28));
    --ha-ui-focus-ring: var(--faserf-focus-ring, 0 0 0 2px color-mix(in srgb, var(--accent, #03a9f4) 45%, transparent));
    --ha-list-padding: 8px 0;
    --ha-list-gap: 4px;
  }

  :host([data-faserf-theme="oled"]) {
    --primary-background-color: #000000;
    --ha-panel-background: #000000;
    --ha-panel-toolbar-background: rgba(10, 10, 14, 0.9);
    --card-background-color: #0a0a0e;
    --ha-card-background: #0a0a0e;
    --secondary-background-color: rgba(255, 255, 255, 0.045);
    --primary-text-color: #f8fafc;
    --secondary-text-color: #94a3b8;
    --divider-color: rgba(255, 255, 255, 0.12);
    --ha-ui-glass-bg: rgba(14, 14, 18, 0.84);
    --ha-ui-glass-elevated: rgba(20, 20, 26, 0.92);
    --ha-ui-glass-border: rgba(255, 255, 255, 0.13);
    --ha-ui-glass-highlight: inset 0 1px 0 rgba(255, 255, 255, 0.1);
  }

  :host([data-faserf-theme="minimal"]) {
    --ha-ui-glass-blur: blur(8px) saturate(110%);
    --ha-ui-glass-bg: var(--ha-card-background, var(--card-background-color, #181a1f));
    --ha-ui-glass-elevated: var(--ha-card-background, var(--card-background-color, #1e2128));
    --ha-ui-glass-highlight: none;
    --ha-ui-shadow-soft: 0 2px 10px rgba(0, 0, 0, 0.1);
    --ha-ui-shadow-float: 0 8px 24px rgba(0, 0, 0, 0.22);
    font-family: "IBM Plex Sans", var(--paper-font-body1_-_font-family, system-ui, -apple-system, sans-serif);
  }

  .gpu-layer {
    transform: translate3d(0, 0, 0);
    backface-visibility: hidden;
    will-change: transform, opacity;
    contain: layout style;
  }

  .ha-ui-spring {
    touch-action: manipulation;
    -webkit-tap-highlight-color: transparent;
    transition:
      transform var(--ha-ui-spring-slow),
      opacity 220ms var(--ha-ui-spring),
      border-color 160ms ease,
      background-color 160ms ease,
      box-shadow 180ms ease;
  }

  @keyframes ha-tab-enter {
    from {
      opacity: 0;
      transform: translate3d(0, 8px, 0);
    }
    to {
      opacity: 1;
      transform: translate3d(0, 0, 0);
    }
  }

  .ha-tab-enter {
    animation: ha-tab-enter 240ms var(--ha-ui-spring) both;
  }

  @keyframes ha-modal-in {
    from {
      opacity: 0;
      transform: translate3d(0, 12px, 0) scale(0.985);
    }
    to {
      opacity: 1;
      transform: translate3d(0, 0, 0) scale(1);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .ha-ui-spring,
    .ha-tab-enter,
    .ha-skeleton,
    .ha-ui-skeleton,
    .ha-ui-skeleton::after {
      animation: none !important;
      transition: none !important;
    }
  }
`, an = o`
  :host {
    display: block;
    min-height: 100vh;
    background: var(--ha-panel-background, var(--primary-background-color, #111827));
    color: var(--primary-text-color, #f3f4f6);
    font-family: var(--paper-font-body1_-_font-family, Roboto, system-ui, -apple-system, sans-serif);
    -webkit-font-smoothing: antialiased;
    --accent: var(--primary-color, #03a9f4);
    --accent-fg: var(--text-primary-color, #ffffff);
    --surface: var(--ha-card-background, var(--card-background-color, #1c1c1c));
    --surface-2: var(--secondary-background-color, rgba(127, 127, 127, 0.08));
    --border: var(--divider-color, rgba(127, 127, 127, 0.22));
    --muted: var(--secondary-text-color, #9ca3af);
    --pos: var(--success-color, #10b981);
    --neg: var(--error-color, #ef4444);
    --warn: var(--warning-color, #f59e0b);
    --card-radius: var(--ha-card-border-radius, 14px);
    --ha-rail-width: 224px;
  }

  * {
    box-sizing: border-box;
  }

  .ha-topbar {
    position: sticky;
    top: 0;
    z-index: 30;
    height: calc(56px + env(safe-area-inset-top, 0px));
    padding: env(safe-area-inset-top, 0px) 10px 0 8px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    background: var(--ha-panel-toolbar-background, var(--ha-ui-glass-elevated, var(--surface)));
    color: var(--app-header-text-color, var(--primary-text-color));
    border-bottom: 1px solid var(--ha-ui-glass-border, var(--border));
    backdrop-filter: var(--ha-ui-glass-blur, blur(24px) saturate(165%));
    -webkit-backdrop-filter: var(--ha-ui-glass-blur, blur(24px) saturate(165%));
  }

  .ha-topbar-left,
  .ha-topbar-right {
    display: flex;
    align-items: center;
    gap: 4px;
    min-width: 0;
  }

  .ha-mobile-more-wrap {
    display: inline-flex;
    position: relative;
  }

  .ha-desktop-action {
    display: none !important;
  }

  @media (min-width: 520px) {
    .ha-mobile-more-wrap {
      display: none !important;
    }
    .ha-desktop-action {
      display: inline-flex !important;
    }
  }

  .ha-overflow-menu {
    position: absolute;
    top: 46px;
    right: 0;
    z-index: 60;
    min-width: 196px;
    background: var(--ha-ui-glass-elevated, var(--surface));
    border: 1px solid var(--ha-ui-glass-border, var(--border));
    border-radius: 14px;
    box-shadow: var(--ha-ui-shadow-float, 0 10px 28px rgba(0, 0, 0, 0.28));
    backdrop-filter: var(--ha-ui-glass-blur, blur(24px) saturate(165%));
    -webkit-backdrop-filter: var(--ha-ui-glass-blur, blur(24px) saturate(165%));
    padding: 6px;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .ha-overflow-item {
    border: none;
    background: transparent;
    color: var(--primary-text-color);
    font: inherit;
    font-size: 0.84rem;
    padding: 9px 10px;
    border-radius: 9px;
    text-align: left;
    cursor: pointer;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
  }

  .ha-overflow-item:hover {
    background: var(--surface-2);
  }

  .ha-topbar-title-wrap {
    display: flex;
    align-items: center;
    gap: 8px;
    min-width: 0;
    margin-left: 2px;
  }

  .ha-topbar-icon {
    width: 30px;
    height: 30px;
    border-radius: 9px;
    display: grid;
    place-items: center;
    flex-shrink: 0;
    background: color-mix(in srgb, var(--accent) 16%, transparent);
    color: var(--accent);
  }

  .ha-topbar-title {
    margin: 0;
    font-size: 1.04rem;
    font-weight: 700;
    letter-spacing: -0.015em;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .ha-icon-btn {
    position: relative;
    width: 40px;
    height: 40px;
    padding: 0;
    border: none;
    border-radius: 50%;
    background: transparent;
    color: var(--app-header-text-color, var(--primary-text-color));
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    flex-shrink: 0;
    transition: background 0.15s ease, transform 0.14s ease;
  }

  .ha-icon-btn:hover:not(:disabled) {
    background: var(--surface-2);
  }

  .ha-icon-btn:active:not(:disabled) {
    transform: scale(0.94);
  }

  .ha-icon-btn.active {
    color: var(--accent);
    background: color-mix(in srgb, var(--accent) 14%, transparent);
  }

  .ha-icon-btn:disabled {
    opacity: 0.45;
    cursor: not-allowed;
  }

  .ha-badge-dot {
    position: absolute;
    top: 7px;
    right: 7px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    border: 2px solid var(--app-header-background-color, var(--surface));
  }

  @keyframes ha-spin {
    to {
      transform: rotate(360deg);
    }
  }

  .ha-spin {
    animation: ha-spin 0.9s linear infinite;
  }

  /* Mobile (<960px): Revera-Style Floating Thumb Dock */
  .ha-dock {
    position: fixed;
    left: max(12px, env(safe-area-inset-left, 0px));
    right: max(12px, env(safe-area-inset-right, 0px));
    bottom: calc(12px + env(safe-area-inset-bottom, 0px));
    z-index: 35;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
    pointer-events: none;
  }

  .ha-nav-strip {
    pointer-events: auto;
    flex: 1 1 auto;
    max-width: 480px;
    display: flex;
    align-items: stretch;
    justify-content: space-around;
    gap: 4px;
    padding: 5px;
    border-radius: 999px;
    background: var(--ha-ui-glass-elevated, var(--surface));
    border: 1px solid var(--ha-ui-glass-border, var(--border));
    box-shadow: var(--ha-ui-glass-highlight), var(--ha-ui-shadow-float, 0 12px 32px rgba(0, 0, 0, 0.28));
    backdrop-filter: var(--ha-ui-glass-blur, blur(28px) saturate(180%));
    -webkit-backdrop-filter: var(--ha-ui-glass-blur, blur(28px) saturate(180%));
  }

  .ha-dock-action {
    pointer-events: auto;
    width: 54px;
    height: 54px;
    border-radius: 50%;
    flex-shrink: 0;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    border: 1px solid var(--ha-ui-glass-border, var(--border));
    background: var(--ha-ui-glass-elevated, var(--surface));
    color: var(--primary-text-color);
    font: inherit;
    box-shadow: var(--ha-ui-glass-highlight), var(--ha-ui-shadow-float, 0 12px 32px rgba(0, 0, 0, 0.28));
    backdrop-filter: var(--ha-ui-glass-blur, blur(28px) saturate(180%));
    -webkit-backdrop-filter: var(--ha-ui-glass-blur, blur(28px) saturate(180%));
    cursor: pointer;
    transition: transform var(--ha-ui-spring-fast, 200ms ease), color 160ms ease, border-color 160ms ease;
  }

  .ha-dock-action-label {
    display: none;
    font-size: 0.84rem;
    font-weight: 600;
  }

  .ha-dock-action:hover {
    border-color: var(--accent);
  }

  .ha-dock-action:active {
    transform: scale(0.94);
  }

  .ha-dock-action.active {
    color: var(--accent);
    border-color: color-mix(in srgb, var(--accent) 45%, var(--ha-ui-glass-border));
    background: color-mix(in srgb, var(--accent) 16%, var(--ha-ui-glass-elevated));
  }

  .ha-nav-strip button {
    position: relative;
    flex: 1 1 0;
    min-width: 0;
    border: none;
    border-radius: 999px;
    padding: 7px 8px;
    background: transparent;
    color: var(--muted);
    font: inherit;
    font-size: 0.69rem;
    font-weight: 600;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 2px;
    cursor: pointer;
    transition: background 180ms ease, color 180ms ease, transform 140ms ease;
  }

  .ha-nav-strip button .ha-nav-label {
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .ha-nav-badge {
    font-size: 0.66rem;
    font-weight: 700;
    padding: 1px 6px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--accent) 18%, transparent);
    color: var(--accent);
    display: none;
  }

  .ha-nav-strip button:hover {
    color: var(--primary-text-color);
    background: var(--surface-2);
  }

  .ha-nav-strip button.active {
    background: color-mix(in srgb, var(--accent) 14%, transparent);
    color: var(--accent);
  }

  .ha-content {
    max-width: 1280px;
    margin: 0 auto;
    padding: 14px max(12px, env(safe-area-inset-right, 0px)) calc(84px + env(safe-area-inset-bottom, 0px)) max(12px, env(safe-area-inset-left, 0px));
  }

  .ha-kpi-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    margin-bottom: 12px;
  }

  .ha-desktop-only {
    display: none;
  }

  .ha-mobile-only {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .ha-mobile-row {
    background: var(--surface-2);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
  }

  @keyframes ha-shimmer {
    0% {
      background-position: -200% 0;
    }
    100% {
      background-position: 200% 0;
    }
  }

  .ha-skeleton {
    border-radius: 10px;
    background: linear-gradient(
      90deg,
      var(--surface-2) 25%,
      color-mix(in srgb, var(--muted) 18%, transparent) 50%,
      var(--surface-2) 75%
    );
    background-size: 200% 100%;
    animation: ha-shimmer 1.3s ease-in-out infinite;
  }

  .ha-toast {
    position: fixed;
    left: 12px;
    right: 12px;
    bottom: calc(76px + env(safe-area-inset-bottom, 0px));
    z-index: 45;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 10px 14px;
    border-radius: 12px;
    background: var(--ha-ui-glass-elevated, var(--surface));
    color: var(--primary-text-color);
    border: 1px solid var(--ha-ui-glass-border, var(--border));
    border-left: 4px solid var(--accent);
    backdrop-filter: var(--ha-ui-glass-blur, blur(20px));
    -webkit-backdrop-filter: var(--ha-ui-glass-blur, blur(20px));
    box-shadow: var(--ha-ui-shadow-float, 0 6px 20px rgba(0, 0, 0, 0.22));
    font-size: 0.85rem;
  }

  .ha-toast.ok {
    border-left-color: var(--pos);
  }

  .ha-toast.err {
    border-left-color: var(--neg);
  }

  .ha-theme-pills {
    display: inline-flex;
    gap: 4px;
    padding: 3px;
    border-radius: 999px;
    background: var(--surface-2);
    border: 1px solid var(--ha-ui-glass-border, var(--border));
  }
  .ha-theme-pill {
    border: none;
    background: transparent;
    color: var(--muted);
    font: inherit;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 4px 9px;
    border-radius: 999px;
    cursor: pointer;
  }
  .ha-theme-pill.active {
    background: var(--accent);
    color: var(--accent-fg, #fff);
  }

  @media (min-width: 640px) {
    .ha-kpi-grid {
      grid-template-columns: repeat(auto-fit, minmax(185px, 1fr));
      gap: 12px;
    }
    .ha-desktop-only {
      display: block;
    }
    .ha-mobile-only {
      display: none;
    }
    .ha-toast {
      left: auto;
      right: 20px;
      bottom: 20px;
      max-width: 420px;
    }
  }

  /* Desktop (>=960px): Adaptive Glass Left Navigation Rail */
  @media (min-width: 960px) {
    .ha-topbar {
      padding-left: calc(var(--ha-rail-width) + 16px);
      padding-right: 18px;
    }
    .ha-dock {
      top: 0;
      bottom: 0;
      left: 0;
      right: auto;
      width: var(--ha-rail-width);
      flex-direction: column;
      justify-content: space-between;
      align-items: stretch;
      padding: 14px 10px 16px;
      background: var(--ha-ui-glass-elevated, var(--surface));
      border-right: 1px solid var(--ha-ui-glass-border, var(--border));
      backdrop-filter: var(--ha-ui-glass-blur, blur(28px) saturate(180%));
      -webkit-backdrop-filter: var(--ha-ui-glass-blur, blur(28px) saturate(180%));
      pointer-events: auto;
      gap: 12px;
    }
    .ha-nav-strip {
      max-width: none;
      flex-direction: column;
      justify-content: flex-start;
      gap: 4px;
      padding: 0;
      border-radius: 0;
      background: transparent;
      border: none;
      box-shadow: none;
      backdrop-filter: none;
      -webkit-backdrop-filter: none;
    }
    .ha-nav-strip button {
      flex: 0 0 auto;
      flex-direction: row;
      justify-content: flex-start;
      gap: 10px;
      border-radius: 12px;
      padding: 10px 12px;
      font-size: 0.84rem;
    }
    .ha-nav-badge {
      display: inline-block;
      margin-left: auto;
    }
    .ha-dock-action {
      width: 100%;
      height: auto;
      border-radius: 12px;
      padding: 10px 12px;
      justify-content: flex-start;
      box-shadow: none;
      background: var(--surface-2);
    }
    .ha-dock-action-label {
      display: inline;
    }
    .ha-content {
      max-width: none;
      margin-left: var(--ha-rail-width);
      padding: 20px 24px 36px;
    }
  }
`;
function on() {
	try {
		if (window.parent && window.parent !== window) {
			if (window.parent.history.length > 1) {
				window.parent.history.back();
				return;
			}
			window.parent.location.assign("/");
			return;
		}
	} catch {}
	window.history.length > 1 ? window.history.back() : window.location.assign("/");
}
function sn(e) {
	e.host.hasAttribute("data-faserf-theme") || function(e) {
		let t = nn();
		return e.setAttribute("data-faserf-theme", t), t;
	}(e.host);
	let t = e.showSidebarToggle ?? !0, n = e.showBack ?? !0;
	return M`
    <header class="ha-topbar">
      <div class="ha-topbar-left">
        ${t ? M`
              <button
                class="ha-icon-btn"
                title="Toggle Home Assistant sidebar"
                aria-label="Toggle Home Assistant sidebar"
                @click=${() => function(e) {
		e.dispatchEvent(new CustomEvent("hass-toggle-menu", {
			bubbles: !0,
			composed: !0
		}));
		try {
			((window.parent?.document)?.querySelector("home-assistant"))?.dispatchEvent(new CustomEvent("hass-toggle-menu", {
				bubbles: !0,
				composed: !0
			}));
		} catch {}
	}(e.host)}
              >
                <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <path d="M3 6h18v2H3V6zm0 5h18v2H3v-2zm0 5h18v2H3v-2z" />
                </svg>
              </button>
            ` : F}
        ${n ? M`
              <button
                class="ha-icon-btn"
                title="Back to Home Assistant"
                aria-label="Back to Home Assistant"
                @click=${() => e.onBack ? e.onBack() : on()}
              >
                <svg width="21" height="21" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
                  <path d="M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z" />
                </svg>
              </button>
            ` : F}
        <div class="ha-topbar-title-wrap">
          <div class="ha-topbar-icon" aria-hidden="true">${e.icon}</div>
          <h1 class="ha-topbar-title">${e.title}</h1>
        </div>
      </div>
      <div class="ha-topbar-right">${e.actions ?? F}</div>
    </header>
  `;
}
function cn(e, t, n, r = "Panel sections", i) {
	let a = M`
    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M19.14 12.94c.04-.31.06-.63.06-.94 0-.31-.02-.63-.06-.94l2.03-1.58a.49.49 0 0 0 .12-.61l-1.92-3.32a.49.49 0 0 0-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54a.484.484 0 0 0-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96a.49.49 0 0 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.04.31-.06.63-.06.94s.02.63.06.94l-2.03 1.58a.49.49 0 0 0-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6A3.6 3.6 0 1 1 12 8.4a3.6 3.6 0 0 1 0 7.2z"/>
    </svg>
  `;
	return M`
    <div class="ha-dock">
      <nav class="ha-nav-strip" aria-label=${r}>
        ${e.map((e) => M`
            <button
              class=${t === e.id ? "active" : ""}
              aria-current=${t === e.id ? "page" : "false"}
              @click=${() => n(e.id)}
            >
              ${e.icon ?? F}
              <span class="ha-nav-label">${e.shortLabel ?? e.label}</span>
              ${e.badge === void 0 ? F : M`<span class="ha-nav-badge">${e.badge}</span>`}
            </button>
          `)}
      </nav>
      ${i ? M`
            <button
              class="ha-dock-action ${i.active ? "active" : ""}"
              title=${i.label ?? "Settings & About"}
              aria-label=${i.label ?? "Settings & About"}
              @click=${i.onClick}
            >
              ${i.icon ?? a}
              <span class="ha-dock-action-label">${i.label ?? "System"}</span>
            </button>
          ` : F}
    </div>
  `;
}
// node_modules/lit-html/directive.js
var ln = {
	ATTRIBUTE: 1,
	CHILD: 2,
	PROPERTY: 3,
	BOOLEAN_ATTRIBUTE: 4,
	EVENT: 5,
	ELEMENT: 6
}, un = (e) => (...t) => ({
	_$litDirective$: e,
	values: t
}), dn = class {
	constructor(e) {}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AT(e, t, n) {
		this._$Ct = e, this._$AM = t, this._$Ci = n;
	}
	_$AS(e, t) {
		return this.update(e, t);
	}
	update(e, t) {
		return this.render(...t);
	}
}, J = class extends dn {
	constructor(e) {
		if (super(e), this.it = F, e.type !== ln.CHILD) throw Error(this.constructor.directiveName + "() can only be used in child bindings");
	}
	render(e) {
		if (e === F || e == null) return this._t = void 0, this.it = e;
		if (e === P) return e;
		if (typeof e != "string") throw Error(this.constructor.directiveName + "() called with a non-string value");
		if (e === this.it) return this._t;
		this.it = e;
		let t = [e];
		return t.raw = t, this._t = {
			_$litType$: this.constructor.resultType,
			strings: t,
			values: []
		};
	}
};
J.directiveName = "unsafeHTML", J.resultType = 1;
var er = un(J), tr = o`
  .ha-glass-card {
    background: var(--ha-ui-glass-bg);
    border: 1px solid var(--ha-ui-glass-border);
    border-radius: var(--card-radius, 14px);
    box-shadow: var(--ha-ui-glass-highlight), var(--ha-card-box-shadow, 0 4px 18px rgba(0, 0, 0, 0.08));
    backdrop-filter: var(--ha-ui-glass-blur);
    -webkit-backdrop-filter: var(--ha-ui-glass-blur);
    padding: 16px;
    margin-bottom: 12px;
    contain: layout style;
    transition:
      transform var(--ha-ui-spring-fast),
      border-color 160ms ease,
      box-shadow 180ms ease;
  }

  .ha-glass-card.interactive:hover {
    border-color: color-mix(in srgb, var(--accent) 42%, var(--ha-ui-glass-border));
    transform: translate3d(0, -1px, 0);
  }

  .ha-hero-card {
    position: relative;
    overflow: hidden;
    background:
      radial-gradient(
        120% 90% at 10% 0%,
        color-mix(in srgb, var(--accent) 16%, transparent) 0%,
        transparent 60%
      ),
      var(--ha-ui-glass-elevated);
    border: 1px solid color-mix(in srgb, var(--accent) 24%, var(--ha-ui-glass-border));
    border-radius: calc(var(--card-radius, 14px) + 2px);
    box-shadow: var(--ha-ui-glass-highlight), var(--ha-ui-shadow-soft);
    backdrop-filter: var(--ha-ui-glass-blur);
    -webkit-backdrop-filter: var(--ha-ui-glass-blur);
    padding: 18px 20px;
    margin-bottom: 14px;
  }

  .ha-hero-eyebrow {
    font-size: 0.74rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--muted);
  }

  .ha-hero-value {
    font-size: clamp(1.7rem, 3.6vw, 2.35rem);
    font-weight: 800;
    letter-spacing: -0.03em;
    margin: 4px 0 6px;
    line-height: 1.1;
  }

  .ha-hero-sub {
    font-size: 0.84rem;
    color: var(--muted);
  }

  .ha-ui-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 999px;
    background: var(--surface-2);
    color: var(--primary-text-color);
    border: 1px solid transparent;
    white-space: nowrap;
  }

  .ha-ui-pill.pos {
    background: rgba(16, 185, 129, 0.14);
    border-color: rgba(16, 185, 129, 0.25);
    color: var(--pos);
  }

  .ha-ui-pill.neg {
    background: rgba(239, 68, 68, 0.14);
    border-color: rgba(239, 68, 68, 0.25);
    color: var(--neg);
  }

  .ha-ui-pill.warn {
    background: rgba(245, 158, 11, 0.14);
    border-color: rgba(245, 158, 11, 0.25);
    color: var(--warn);
  }

  .ha-ui-pill.accent {
    background: color-mix(in srgb, var(--accent) 16%, transparent);
    border-color: color-mix(in srgb, var(--accent) 30%, transparent);
    color: color-mix(in srgb, var(--accent) 82%, var(--primary-text-color));
  }

  .ha-ui-btn {
    border: 1px solid var(--ha-ui-glass-border);
    border-radius: 10px;
    padding: 8px 14px;
    cursor: pointer;
    font: inherit;
    font-size: 0.84rem;
    font-weight: 600;
    background: var(--surface);
    color: var(--primary-text-color);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 6px;
    transition:
      transform 120ms var(--ha-ui-spring),
      border-color 160ms ease,
      background-color 160ms ease;
  }

  .ha-ui-btn:hover:not(:disabled) {
    border-color: var(--accent);
  }

  .ha-ui-btn:active:not(:disabled) {
    transform: scale(0.97);
  }

  .ha-ui-btn:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }

  .ha-ui-btn.primary {
    background: var(--accent);
    color: var(--accent-fg, #ffffff);
    border-color: transparent;
  }

  .ha-ui-modal-backdrop {
    position: fixed;
    inset: 0;
    z-index: 60;
    display: grid;
    place-items: center;
    padding: 16px;
    background: rgba(0, 0, 0, 0.56);
    backdrop-filter: blur(8px);
    -webkit-backdrop-filter: blur(8px);
  }

  .ha-ui-modal {
    width: min(560px, 100%);
    max-height: 86vh;
    overflow-y: auto;
    border-radius: 16px;
    background: var(--ha-ui-glass-elevated);
    border: 1px solid var(--ha-ui-glass-border);
    box-shadow: var(--ha-ui-glass-highlight), var(--ha-ui-shadow-float);
    backdrop-filter: var(--ha-ui-glass-blur);
    -webkit-backdrop-filter: var(--ha-ui-glass-blur);
    padding: 18px 20px;
    animation: ha-modal-in 240ms var(--ha-ui-spring) both;
  }

  .ha-ui-empty {
    text-align: center;
    padding: 28px 16px;
    color: var(--muted);
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 8px;
  }

  .ha-ui-empty-title {
    font-size: 0.96rem;
    font-weight: 600;
    color: var(--primary-text-color);
  }

  .ha-ui-skeleton {
    position: relative;
    overflow: hidden;
    border-radius: 12px;
    background: var(--surface-2);
    contain: strict;
  }

  .ha-ui-skeleton::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(
      90deg,
      transparent 0%,
      color-mix(in srgb, var(--muted) 16%, transparent) 50%,
      transparent 100%
    );
    animation: ha-shimmer-gpu 1.35s var(--ha-ui-spring) infinite;
    will-change: transform;
  }

  @keyframes ha-shimmer-gpu {
    from {
      transform: translate3d(-100%, 0, 0);
    }
    to {
      transform: translate3d(100%, 0, 0);
    }
  }
`;
function Y(e, t = "neutral") {
	return M`<span class="ha-ui-pill ${t === "neutral" ? "" : t}">${e}</span>`;
}
function nr(e) {
	return M`
    <section class="ha-hero-card gpu-layer">
      <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap">
        <div>
          <div class="ha-hero-eyebrow">${e.eyebrow}</div>
          <div class="ha-hero-value">${e.value}</div>
          ${e.subtitle ? M`<div class="ha-hero-sub">${e.subtitle}</div>` : F}
        </div>
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
          ${e.badge ?? F}
          ${e.actions ?? F}
        </div>
      </div>
    </section>
  `;
}
function rr(e = 4, t = 88) {
	return M`
    <div class="ha-kpi-grid" aria-busy="true" aria-label="Loading">
      ${Array.from({ length: e }).map(() => M`<div class="ha-ui-skeleton" style="height:${t}px"></div>`)}
    </div>
  `;
}
function ir(e = 4, t = 44) {
	return M`
    <div style="display:flex;flex-direction:column;gap:8px" aria-busy="true">
      ${Array.from({ length: e }).map(() => M`<div class="ha-ui-skeleton" style="height:${t}px"></div>`)}
    </div>
  `;
}
function X(e) {
	return M`
    <div class="ha-ui-empty">
      <div class="ha-ui-empty-title">${e.title}</div>
      ${e.subtitle ? M`<div style="font-size:0.84rem;max-width:380px">${e.subtitle}</div>` : F}
      ${e.actionLabel && e.onAction ? M`<button class="ha-ui-btn primary" @click=${e.onAction}>${e.actionLabel}</button>` : F}
    </div>
  `;
}
function ar(e) {
	return e.open ? M`
    <div
      class="ha-ui-modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-label=${e.title}
      @click=${(t) => {
		t.target === t.currentTarget && e.onClose();
	}}
    >
      <div class="ha-ui-modal gpu-layer">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:12px">
          <h3 style="margin:0;font-size:1.05rem;font-weight:700">${e.title}</h3>
          <button class="ha-icon-btn" aria-label="Close" @click=${e.onClose}>✕</button>
        </div>
        <div>${e.body}</div>
        ${e.footer ? M`<div style="margin-top:14px;display:flex;justify-content:flex-end;gap:8px">${e.footer}</div>` : F}
      </div>
    </div>
  ` : F;
}
// shared/ha-ui/about-view.ts
var or = o`
  .ha-subtabs {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-bottom: 14px;
  }
  .ha-subtab {
    border: 1px solid var(--ha-ui-glass-border);
    background: var(--ha-ui-glass-bg);
    color: var(--muted);
    border-radius: 999px;
    padding: 6px 14px;
    font: inherit;
    font-size: 0.8rem;
    font-weight: 600;
    cursor: pointer;
    transition: all 180ms var(--ha-ui-spring);
  }
  .ha-subtab.active {
    background: var(--accent);
    color: var(--accent-fg, #fff);
    border-color: transparent;
  }
  .ha-link-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 10px;
    margin-bottom: 12px;
  }
  .ha-link-tile {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 12px 14px;
    border-radius: 12px;
    background: var(--surface-2);
    border: 1px solid var(--ha-ui-glass-border);
    color: var(--primary-text-color);
    text-decoration: none;
    transition: transform var(--ha-ui-spring-fast), border-color 180ms ease;
  }
  .ha-link-tile:hover {
    border-color: var(--accent);
    transform: translate3d(0, -1px, 0);
  }
  .ha-md h4 {
    margin: 14px 0 6px;
    font-size: 0.94rem;
    color: var(--primary-text-color);
  }
  .ha-md p,
  .ha-md li {
    font-size: 0.85rem;
    line-height: 1.55;
    color: var(--primary-text-color);
  }
  .ha-md code {
    padding: 1px 5px;
    border-radius: 5px;
    background: var(--surface-2);
    font-size: 0.8em;
  }
  .ha-md pre {
    overflow-x: auto;
    padding: 10px 12px;
    border-radius: 10px;
    background: var(--surface-2);
    border: 1px solid var(--ha-ui-glass-border);
    font-size: 0.78rem;
  }
  .ha-md a {
    color: var(--accent);
  }
  .ha-issue-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 10px;
    padding: 10px 0;
    border-bottom: 1px solid var(--ha-ui-glass-border);
    text-decoration: none;
    color: inherit;
  }
  .ha-issue-row:last-child {
    border-bottom: none;
  }
  .ha-issue-row:hover strong {
    color: var(--accent);
  }
`;
async function sr(e) {
	if (!e) return [];
	let t = await fetch(`https://api.github.com/repos/${e}/issues?state=open&per_page=8`, { headers: { Accept: "application/vnd.github+json" } });
	if (!t.ok) throw Error(`GitHub API ${t.status}`);
	return (await t.json()).filter((e) => !e.pull_request);
}
function cr(e, t, n, r) {
	let i = e.issueTracker ? `${e.issueTracker.replace(/\/$/, "")}/new/choose` : "";
	return M`
    <div class="ha-tab-enter">
      ${nr({
		eyebrow: e.domain,
		value: e.name,
		subtitle: `License: ${e.license}${e.codeowners.length ? ` • Maintainers: ${e.codeowners.join(", ")}` : ""}`,
		badge: Y(`v${e.version}`, "accent"),
		actions: i ? M`
              <a class="ha-ui-btn primary" href=${i} target="_blank" rel="noopener noreferrer">
                Report Issue
              </a>
            ` : void 0
	})}

      <div class="ha-subtabs" role="tablist" aria-label="About sections">
        <button class="ha-subtab ${t.subTab === "overview" ? "active" : ""}" @click=${() => n({ subTab: "overview" })}>
          Overview & Credits
        </button>
        <button class="ha-subtab ${t.subTab === "readme" ? "active" : ""}" @click=${() => n({ subTab: "readme" })}>
          README (${e.readmeSections.length})
        </button>
        <button class="ha-subtab ${t.subTab === "issues" ? "active" : ""}" @click=${() => n({ subTab: "issues" })}>
          Open Issues ${t.issues ? `(${t.issues.length})` : ""}
        </button>
      </div>

      ${t.subTab === "overview" ? M`
            <div class="ha-link-grid">
              ${e.documentation ? M`
                    <a class="ha-link-tile" href=${e.documentation} target="_blank" rel="noopener noreferrer">
                      <span class="ha-hero-eyebrow">Repository</span>
                      <strong>GitHub & Docs ↗</strong>
                    </a>
                  ` : F}
              ${e.issueTracker ? M`
                    <a class="ha-link-tile" href=${e.issueTracker} target="_blank" rel="noopener noreferrer">
                      <span class="ha-hero-eyebrow">Support</span>
                      <strong>Issue Tracker ↗</strong>
                    </a>
                  ` : F}
              <div class="ha-link-tile">
                <span class="ha-hero-eyebrow">License</span>
                <strong>${e.license}</strong>
              </div>
            </div>

            <div class="ha-glass-card">
              <div class="ha-hero-eyebrow">Credits & Attribution</div>
              <p style="margin:8px 0 0;font-size:0.86rem;line-height:1.5">
                Built with the <strong>HA-UI Standard</strong>${e.codeowners.length ? ` (${e.codeowners.join(", ")})` : ""}.
              </p>
              ${e.credits.length ? M`
                    <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px">
                      ${e.credits.map((e) => Y(e, "neutral"))}
                    </div>
                  ` : F}
            </div>
          ` : t.subTab === "readme" ? lr(e, t, n) : ur(e, t, i, r)}
    </div>
  `;
}
function lr(e, t, n) {
	if (!e.readmeSections.length) return X({
		title: "No README found",
		subtitle: "Add a README.md to the repository root."
	});
	let r = e.readmeSections.find((e) => e.id === t.readmeSectionId) ?? e.readmeSections[0];
	return M`
    <div class="ha-subtabs" aria-label="README chapters">
      ${e.readmeSections.map((e) => M`
          <button
            class="ha-subtab ${e.id === r.id ? "active" : ""}"
            @click=${() => n({ readmeSectionId: e.id })}
          >
            ${e.title}
          </button>
        `)}
    </div>
    <div class="ha-glass-card ha-md">
      <h3 style="margin:0 0 8px;font-size:1.05rem">${r.title}</h3>
      ${er(r.html)}
    </div>
  `;
}
function ur(e, t, n, r) {
	if (t.issuesLoading) return ir(4, 52);
	if (t.issuesError) return X({
		title: "Could not load GitHub issues",
		subtitle: t.issuesError,
		actionLabel: r ? "Retry" : void 0,
		onAction: r
	});
	let i = t.issues ?? [];
	return i.length ? M`
    <div class="ha-glass-card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">
        <span class="ha-hero-eyebrow">Open GitHub Issues (${e.githubRepo})</span>
        ${r ? M`<button class="ha-ui-btn" style="padding:4px 10px;font-size:0.76rem" @click=${r}>Refresh</button>` : F}
      </div>
      ${i.map((e) => M`
          <a class="ha-issue-row" href=${e.html_url} target="_blank" rel="noopener noreferrer">
            <div>
              <strong>#${e.number} ${e.title}</strong>
              <div style="font-size:0.76rem;color:var(--muted);margin-top:3px">
                Opened ${e.created_at.slice(0, 10)}
              </div>
            </div>
            <div style="display:flex;gap:4px;flex-wrap:wrap">
              ${(e.labels ?? []).slice(0, 2).map((e) => Y(e.name, "accent"))}
            </div>
          </a>
        `)}
    </div>
  ` : X({
		title: "No Open Issues",
		subtitle: e.githubRepo ? `Everything looks clean in ${e.githubRepo}.` : "No GitHub repository linked.",
		actionLabel: n ? "Open New Issue" : void 0,
		onAction: n ? () => window.open(n, "_blank", "noopener,noreferrer") : void 0
	});
}
o`
  .ha-md-rich {
    font-size: 0.88rem;
    line-height: 1.52;
    word-break: break-word;
  }
  .ha-md-rich h1,
  .ha-md-rich h2,
  .ha-md-rich h3,
  .ha-md-rich h4 {
    margin: 10px 0 4px;
    font-weight: 700;
    line-height: 1.3;
  }
  .ha-md-rich p {
    margin: 0 0 8px;
  }
  .ha-md-rich p:last-child {
    margin-bottom: 0;
  }
  .ha-md-rich ul,
  .ha-md-rich ol {
    margin: 4px 0 8px;
    padding-left: 20px;
  }
  .ha-md-rich blockquote {
    margin: 6px 0;
    padding: 6px 12px;
    border-left: 3px solid var(--accent);
    background: var(--surface-2);
    border-radius: 0 8px 8px 0;
    color: var(--muted);
  }
  .ha-md-rich code {
    font-family: var(--paper-font-code_-_font-family, ui-monospace, SFMono-Regular, monospace);
    font-size: 0.82em;
    padding: 1px 5px;
    border-radius: 5px;
    background: var(--surface-2);
  }
  .ha-md-rich pre {
    margin: 8px 0;
    padding: 10px 12px;
    border-radius: 10px;
    background: rgba(0, 0, 0, 0.28);
    border: 1px solid var(--ha-ui-glass-border);
    overflow-x: auto;
    font-size: 0.8rem;
  }
  .ha-md-rich pre code {
    background: transparent;
    padding: 0;
  }
  .ha-md-rich table {
    width: 100%;
    border-collapse: collapse;
    margin: 8px 0;
    font-size: 0.82rem;
  }
  .ha-md-rich th,
  .ha-md-rich td {
    padding: 6px 8px;
    border: 1px solid var(--ha-ui-glass-border);
    text-align: left;
  }
  .ha-file-badge {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 1px 8px;
    border-radius: 999px;
    background: color-mix(in srgb, var(--accent) 14%, transparent);
    border: 1px solid color-mix(in srgb, var(--accent) 28%, transparent);
    color: var(--accent);
    font-family: var(--paper-font-code_-_font-family, ui-monospace, monospace);
    font-size: 0.78em;
    cursor: pointer;
    text-decoration: none;
  }
`, o`
    .ha-chat-shell {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .ha-chat-feed {
      display: flex;
      flex-direction: column;
      gap: 10px;
      max-height: 58vh;
      overflow-y: auto;
      padding: 4px 2px;
    }
    .ha-chat-msg {
      max-width: min(88%, 680px);
      padding: 11px 14px;
      border-radius: 16px;
      border: 1px solid var(--ha-ui-glass-border);
      background: var(--ha-ui-glass-bg);
      backdrop-filter: var(--ha-ui-glass-blur);
      -webkit-backdrop-filter: var(--ha-ui-glass-blur);
      animation: ha-tab-enter 220ms var(--ha-ui-spring) both;
    }
    .ha-chat-msg.user {
      align-self: flex-end;
      background: color-mix(in srgb, var(--accent) 18%, var(--ha-ui-glass-elevated));
      border-color: color-mix(in srgb, var(--accent) 34%, var(--ha-ui-glass-border));
      border-bottom-right-radius: 5px;
    }
    .ha-chat-msg.assistant {
      align-self: flex-start;
      border-bottom-left-radius: 5px;
    }
    .ha-chat-msg.system {
      align-self: center;
      max-width: 100%;
      font-size: 0.8rem;
      color: var(--muted);
    }
    .ha-chat-meta {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 0.72rem;
      color: var(--muted);
      margin-bottom: 5px;
    }
    .ha-chat-time {
      font-size: 0.68rem;
      color: var(--muted);
      text-align: right;
      margin-top: 5px;
      opacity: 0.78;
    }
    .ha-steps-card,
    .ha-tool-group {
      margin-top: 8px;
      padding: 8px 10px;
      border-radius: 12px;
      background: var(--surface-2);
      border: 1px solid var(--ha-ui-glass-border);
      font-size: 0.8rem;
    }
    .ha-step-row {
      display: flex;
      align-items: center;
      gap: 7px;
      padding: 3px 0;
    }
    .ha-diff-block {
      margin-top: 8px;
      padding: 8px 10px;
      border-radius: 10px;
      background: rgba(0, 0, 0, 0.25);
      border: 1px solid var(--ha-ui-glass-border);
      font-family: var(--paper-font-code_-_font-family, ui-monospace, monospace);
      font-size: 0.76rem;
      white-space: pre-wrap;
      overflow-x: auto;
    }
    .ha-quick-replies {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 8px;
    }
    .ha-chat-composer {
      display: flex;
      gap: 8px;
      align-items: flex-end;
      padding: 8px;
      border-radius: 16px;
      background: var(--ha-ui-glass-elevated);
      border: 1px solid var(--ha-ui-glass-border);
      backdrop-filter: var(--ha-ui-glass-blur);
      -webkit-backdrop-filter: var(--ha-ui-glass-blur);
    }
    .ha-chat-input {
      flex: 1 1 auto;
      min-height: 40px;
      max-height: 150px;
      resize: vertical;
      border: none;
      background: transparent;
      color: var(--primary-text-color);
      font: inherit;
      font-size: 0.88rem;
      padding: 6px 8px;
      outline: none;
    }
  `;
// shared/ha-ui/config-view.ts
var dr = o`
  .ha-cfg-field {
    display: flex;
    flex-direction: column;
    gap: 5px;
    margin-bottom: 12px;
  }
  .ha-cfg-label {
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--primary-text-color);
  }
  .ha-cfg-input,
  .ha-cfg-select {
    width: 100%;
    padding: 9px 12px;
    border-radius: 10px;
    border: 1px solid var(--ha-ui-glass-border);
    background: var(--surface-2);
    color: var(--primary-text-color);
    font: inherit;
    font-size: 0.86rem;
  }
  .ha-cfg-toggle-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 10px 12px;
    border-radius: 10px;
    background: var(--surface-2);
    border: 1px solid var(--ha-ui-glass-border);
    margin-bottom: 10px;
  }
`;
async function ei(e, t, n) {
	let r = await e.callApi("GET", `config/config_entries/entry?domain=${encodeURIComponent(t)}`);
	if (!r.length) return {
		entries: [],
		flow: null,
		values: {},
		loading: !1
	};
	let i = r.find((e) => e.entry_id === n) ?? r[0];
	if (i.supports_options === !1) return {
		entries: r,
		selectedEntryId: i.entry_id,
		flow: null,
		values: {},
		loading: !1
	};
	let a = await e.callApi("POST", "config/config_entries/options/flow", { handler: i.entry_id }), o = {};
	for (let e of a.data_schema ?? []) {
		let t = e.description?.suggested_value;
		o[e.name] = t === void 0 ? e.default ?? "" : t;
	}
	return {
		entries: r,
		selectedEntryId: i.entry_id,
		flow: a,
		values: o,
		loading: !1,
		error: ""
	};
}
async function ti(e, t, n) {
	return e.callApi("POST", `config/config_entries/options/flow/${t}`, n);
}
function ni(e, t, n, r, i, a) {
	let o = nn(), s = a ? M`
        <div class="ha-glass-card">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
            <div>
              <div class="ha-hero-eyebrow">Appearance (This Device)</div>
              <div style="font-size:0.82rem;color:var(--muted);margin-top:2px">Choose your preferred theme preset.</div>
            </div>
            <div style="display:flex;gap:6px;flex-wrap:wrap">
              ${en.map((e) => M`
                  <button
                    class="ha-ui-btn ${o === e.id ? "primary" : ""}"
                    style="padding:6px 12px;font-size:0.78rem"
                    @click=${() => {
		(function(e, t) {
			try {
				globalThis.localStorage?.setItem(tn, e);
			} catch {}
			return t && t.setAttribute("data-faserf-theme", e), e;
		})(e.id, a), a.requestUpdate?.();
	}}
                  >
                    ${e.label}
                  </button>
                `)}
            </div>
          </div>
        </div>
      ` : F;
	if (t.loading) return M`${s}${ir(4, 54)}`;
	let c = t.entries ?? [];
	if (!c.length) return M`${s}${X({
		title: "No Config Entries Found",
		subtitle: `Configure ${e} in Home Assistant Settings -> Devices & Services.`,
		actionLabel: "Open HA Integrations",
		onAction: () => window.parent?.location?.assign("/config/integrations")
	})}`;
	let l = c.find((e) => e.entry_id === t.selectedEntryId) ?? c[0], u = t.flow?.data_schema ?? [];
	return M`
    <div class="ha-tab-enter">
      ${s}
      ${nr({
		eyebrow: "Integration Config",
		value: l.title || e,
		subtitle: `Entry state: ${l.state}`,
		badge: Y(l.state === "loaded" ? "Loaded" : l.state, l.state === "loaded" ? "pos" : "warn"),
		actions: M`
          <a class="ha-ui-btn" href=${`/config/integrations/integration/${e}`} target="_top">
            HA Settings ↗
          </a>
        `
	})}

      ${c.length > 1 ? M`
            <div class="ha-glass-card">
              <label class="ha-cfg-label" for="ha-cfg-entry">Config Entry</label>
              <select
                id="ha-cfg-entry"
                class="ha-cfg-select"
                .value=${l.entry_id}
                @change=${(e) => i(e.target.value)}
              >
                ${c.map((e) => M`<option value=${e.entry_id}>${e.title}</option>`)}
              </select>
            </div>
          ` : F}

      <div class="ha-glass-card">
        ${u.length ? M`
              ${u.map((e) => ri(e, t.values[e.name], n))}
              ${t.error ? M`<div style="color:var(--neg);font-size:0.84rem;margin-bottom:10px">${t.error}</div>` : F}
              ${t.savedMsg ? M`<div style="color:var(--pos);font-size:0.84rem;margin-bottom:10px">${t.savedMsg}</div>` : F}
              <div style="display:flex;gap:8px;justify-content:flex-end;margin-top:8px">
                <button class="ha-ui-btn" ?disabled=${t.saving} @click=${() => i(l.entry_id)}>Reset</button>
                <button class="ha-ui-btn primary" ?disabled=${t.saving} @click=${r}>
                  ${t.saving ? "Saving..." : "Save Options"}
                </button>
              </div>
            ` : X({
		title: "No Inline Options Available",
		subtitle: "This integration uses multi-step or entity-based configuration in Home Assistant Settings.",
		actionLabel: "Open in HA Settings",
		onAction: () => window.parent?.location?.assign(`/config/integrations/integration/${e}`)
	})}
      </div>
    </div>
  `;
}
function ri(e, t, n) {
	let r = e.name.replace(/_/g, " ").replace(/\b\w/g, (e) => e.toUpperCase());
	if (e.type === "boolean" || e.selector?.boolean !== void 0) return M`
      <label class="ha-cfg-toggle-row">
        <span class="ha-cfg-label">${r}</span>
        <input
          type="checkbox"
          .checked=${!!t}
          @change=${(t) => n(e.name, t.target.checked)}
        />
      </label>
    `;
	let i = e.options ?? e.selector?.select?.options;
	if (i) {
		let a = Array.isArray(i) ? i.map((e) => Array.isArray(e) ? [String(e[0]), String(e[1])] : [String(e), String(e)]) : Object.entries(i).map(([e, t]) => [e, String(t)]);
		return M`
      <div class="ha-cfg-field">
        <label class="ha-cfg-label">${r}</label>
        <select
          class="ha-cfg-select"
          .value=${String(t ?? "")}
          @change=${(t) => n(e.name, t.target.value)}
        >
          ${a.map(([e, t]) => M`<option value=${e}>${t}</option>`)}
        </select>
      </div>
    `;
	}
	let a = e.type === "integer" || e.type === "float" || !!e.selector?.number, o = e.name.includes("token") || e.name.includes("password") || e.name.includes("key");
	return M`
    <div class="ha-cfg-field">
      <label class="ha-cfg-label">${r}</label>
      <input
        class="ha-cfg-input"
        type=${a ? "number" : o ? "password" : "text"}
        .value=${String(t ?? "")}
        @input=${(t) => {
		let r = t.target.value;
		n(e.name, a ? r === "" ? 0 : Number(r) : r);
	}}
      />
    </div>
  `;
}
// shared/ha-ui/controls.ts
var ii = o`
  .ha-filter-bar {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 12px;
  }
  .ha-filter-top {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }
  .ha-search-wrap {
    position: relative;
    flex: 1 1 220px;
    min-width: 0;
  }
  .ha-search-input {
    width: 100%;
    padding: 9px 12px 9px 34px;
    border-radius: 12px;
    border: 1px solid var(--ha-ui-glass-border);
    background: var(--ha-ui-glass-bg);
    color: var(--primary-text-color);
    font: inherit;
    font-size: 0.86rem;
    outline: none;
    transition: border-color 150ms ease, box-shadow 150ms ease;
  }
  .ha-search-input:focus {
    border-color: var(--accent);
    box-shadow: var(--ha-ui-focus-ring);
  }
  .ha-search-icon {
    position: absolute;
    left: 11px;
    top: 50%;
    transform: translateY(-50%);
    color: var(--muted);
    pointer-events: none;
  }
  .ha-chip-row {
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-x: auto;
    padding-bottom: 2px;
    scrollbar-width: none;
  }
  .ha-chip-row::-webkit-scrollbar {
    display: none;
  }
  .ha-chip {
    border: 1px solid var(--ha-ui-glass-border);
    background: var(--ha-ui-glass-bg);
    color: var(--muted);
    border-radius: 999px;
    padding: 5px 12px;
    font: inherit;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: all 160ms var(--ha-ui-spring);
  }
  .ha-chip.active {
    background: color-mix(in srgb, var(--accent) 18%, transparent);
    color: var(--accent);
    border-color: color-mix(in srgb, var(--accent) 42%, transparent);
  }
  .ha-seg {
    display: inline-flex;
    padding: 3px;
    border-radius: 12px;
    background: var(--surface-2);
    border: 1px solid var(--ha-ui-glass-border);
    gap: 2px;
  }
  .ha-seg button {
    border: none;
    border-radius: 9px;
    padding: 6px 12px;
    background: transparent;
    color: var(--muted);
    font: inherit;
    font-size: 0.78rem;
    font-weight: 600;
    cursor: pointer;
    transition: background 150ms ease, color 150ms ease;
  }
  .ha-seg button.active {
    background: var(--ha-ui-glass-elevated);
    color: var(--primary-text-color);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.14);
  }
  .ha-prog-track {
    height: 8px;
    border-radius: 999px;
    background: var(--surface-2);
    overflow: hidden;
  }
  .ha-prog-fill {
    height: 100%;
    border-radius: 999px;
    background: var(--accent);
    transition: width 320ms var(--ha-ui-spring);
  }
  .ha-prog-fill.pos { background: var(--pos); }
  .ha-prog-fill.warn { background: var(--warn); }
  .ha-prog-fill.neg { background: var(--neg); }

  .ha-table-wrap {
    overflow-x: auto;
    border-radius: 12px;
  }
  .ha-data-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.85rem;
  }
  .ha-data-table th {
    text-align: left;
    font-size: 0.74rem;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--muted);
    padding: 9px 10px;
    border-bottom: 1px solid var(--ha-ui-glass-border);
    white-space: nowrap;
  }
  .ha-data-table td {
    padding: 10px;
    border-bottom: 1px solid color-mix(in srgb, var(--ha-ui-glass-border) 65%, transparent);
    vertical-align: middle;
  }
  .ha-data-table tr:last-child td {
    border-bottom: none;
  }
  .ha-data-table tr:hover td {
    background: color-mix(in srgb, var(--surface-2) 60%, transparent);
  }
  .ha-mobile-cards {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .ha-mobile-card {
    padding: 12px;
    border-radius: 12px;
    background: var(--surface-2);
    border: 1px solid var(--ha-ui-glass-border);
  }
  @media (min-width: 640px) {
    .ha-mobile-cards {
      display: none;
    }
  }
  @media (max-width: 639px) {
    .ha-table-wrap {
      display: none;
    }
  }

  .ha-drawer-backdrop {
    position: fixed;
    inset: 0;
    z-index: 65;
    background: rgba(0, 0, 0, 0.52);
    backdrop-filter: blur(6px);
    -webkit-backdrop-filter: blur(6px);
    display: flex;
    justify-content: flex-end;
    align-items: flex-end;
  }
  .ha-drawer {
    width: 100%;
    max-height: 84vh;
    overflow-y: auto;
    border-radius: 20px 20px 0 0;
    background: var(--ha-ui-glass-elevated);
    border-top: 1px solid var(--ha-ui-glass-border);
    box-shadow: var(--ha-ui-shadow-float);
    padding: 18px 18px calc(18px + env(safe-area-inset-bottom, 0px));
    animation: ha-modal-in 220ms var(--ha-ui-spring) both;
  }
  @media (min-width: 640px) {
    .ha-drawer-backdrop {
      align-items: stretch;
    }
    .ha-drawer {
      width: min(440px, 92vw);
      height: 100%;
      max-height: 100%;
      border-radius: 20px 0 0 20px;
      border-top: none;
      border-left: 1px solid var(--ha-ui-glass-border);
      padding: 20px;
    }
  }

  .ha-pulse {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    font-size: 0.76rem;
    color: var(--muted);
  }
  .ha-pulse-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--pos);
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--pos) 22%, transparent);
  }
  .ha-pulse-dot.off {
    background: var(--neg);
    box-shadow: 0 0 0 3px color-mix(in srgb, var(--neg) 22%, transparent);
  }
`;
function ai(e) {
	return M`
    <div class="ha-filter-bar">
      <div class="ha-filter-top">
        <div class="ha-search-wrap">
          <svg class="ha-search-icon" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
            <path d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/>
          </svg>
          <input
            class="ha-search-input"
            type="search"
            data-ha-search
            placeholder=${e.placeholder ?? "Search..."}
            .value=${e.query}
            @input=${(t) => e.onQueryChange(t.target.value)}
          />
        </div>
        ${e.countLabel ? Y(e.countLabel, "neutral") : F}
        ${e.rightSlot ?? F}
      </div>
      ${e.chips?.length && e.onChipChange ? M`
            <div class="ha-chip-row" role="tablist">
              ${e.chips.map((t) => M`
                  <button
                    class="ha-chip ${e.activeChip === t.id ? "active" : ""}"
                    @click=${() => e.onChipChange?.(t.id)}
                  >
                    ${t.label}${t.count === void 0 ? "" : ` (${t.count})`}
                  </button>
                `)}
            </div>
          ` : F}
    </div>
  `;
}
function oi(e, t, n, r = "View options") {
	return M`
    <div class="ha-seg" role="group" aria-label=${r}>
      ${e.map((e) => M`
          <button
            class=${t === e.id ? "active" : ""}
            aria-pressed=${t === e.id ? "true" : "false"}
            @click=${() => n(e.id)}
          >
            ${e.label}
          </button>
        `)}
    </div>
  `;
}
function si(e, t, n) {
	return M`
    <div class="ha-table-wrap">
      <table class="ha-data-table">
        <thead>
          <tr>${t.map((e) => M`<th>${e.label}</th>`)}</tr>
        </thead>
        <tbody>
          ${e.map((e) => M`<tr>${t.map((t) => M`<td>${t.render(e)}</td>`)}</tr>`)}
        </tbody>
      </table>
    </div>
    <div class="ha-mobile-cards">
      ${e.map((e) => M`<div class="ha-mobile-card">${n(e)}</div>`)}
    </div>
  `;
}
function ci(e, t = "info", n, r, i) {
	return e ? M`
    <div class="ha-toast ${t === "info" ? "" : t}" role="status" aria-live="polite">
      <span>${e}</span>
      <div style="display:flex;align-items:center;gap:6px">
        ${n && r ? M`<button class="ha-ui-btn" style="padding:4px 10px;font-size:0.76rem" @click=${r}>${n}</button>` : F}
        ${i ? M`<button class="ha-icon-btn" style="width:28px;height:28px" aria-label="Dismiss" @click=${i}>✕</button>` : F}
      </div>
    </div>
  ` : F;
}
// panel/src/drive-view.ts
function Z(e) {
	if (!e || e <= 0) return "—";
	let t = [
		"B",
		"KB",
		"MB",
		"GB",
		"TB"
	], n = 0, r = e;
	for (; r >= 1024 && n < t.length - 1;) r /= 1024, n++;
	return `${r.toFixed(n === 0 ? 0 : 1)} ${t[n]}`;
}
function li(e) {
	let t = e.query.trim().toLowerCase(), n = e.items.filter((e) => !t || e.name.toLowerCase().includes(t)), r = e.currentPath.split("/").filter(Boolean);
	return M`
    <div class="ha-tab-enter">
      ${e.inTrash ? M`
            <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
              <div>
                <div class="ha-hero-eyebrow">Soft Trash</div>
                <strong style="font-size:0.95rem">${n.length} item(s)</strong>
              </div>
              ${e.onEmptyTrash && n.length ? M`<button class="ha-ui-btn" ?disabled=${e.busy} @click=${e.onEmptyTrash}>Empty Trash</button>` : F}
            </div>
          ` : M`
            <div class="ha-glass-card" style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap">
              <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;font-size:0.86rem">
                <button class="ha-chip ${e.currentPath === "/" ? "active" : ""}" @click=${() => e.onNavigate("/")}>
                  My Drive
                </button>
                ${r.map((t, n) => {
		let i = "/" + r.slice(0, n + 1).join("/");
		return M`
                    <span style="color:var(--muted)">/</span>
                    <button class="ha-chip ${n === r.length - 1 ? "active" : ""}" @click=${() => e.onNavigate(i)}>
                      ${t}
                    </button>
                  `;
	})}
              </div>
              <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
                ${e.onNewFolder ? M`<button class="ha-ui-btn" ?disabled=${e.busy} @click=${e.onNewFolder}>+ Folder</button>` : F}
                ${e.onUpload ? M`
                      <label class="ha-ui-btn primary" style="cursor:pointer">
                        Upload
                        <input
                          type="file"
                          multiple
                          hidden
                          @change=${(t) => {
		let n = t.target.files;
		n?.length && e.onUpload?.(n);
	}}
                        />
                      </label>
                    ` : F}
              </div>
            </div>
          `}

      ${ai({
		query: e.query,
		placeholder: e.inTrash ? "Filter trash..." : "Filter files & folders...",
		onQueryChange: e.onQuery,
		countLabel: `${n.length} items`,
		rightSlot: oi([{
			id: "grid",
			label: "Grid"
		}, {
			id: "list",
			label: "List"
		}], e.viewMode, e.onViewMode, "View mode")
	})}

      ${n.length === 0 ? X({
		title: e.inTrash ? "Trash is Empty" : "Folder is Empty",
		subtitle: e.inTrash ? "Deleted files appear here for recovery." : "Upload files or create a folder to get started."
	}) : e.viewMode === "grid" ? M`
              <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:10px">
                ${n.map((t) => M`
                    <div class="ha-glass-card interactive" style="margin:0;display:flex;flex-direction:column;justify-content:space-between;gap:10px">
                      <div style="cursor:pointer" @click=${() => e.onOpenItem(t)}>
                        <div style="font-size:1.5rem;margin-bottom:6px">${t.is_dir ? "📁" : "📄"}</div>
                        <strong style="font-size:0.88rem;word-break:break-word">${t.name}</strong>
                        <div style="font-size:0.75rem;color:var(--muted);margin-top:3px">
                          ${t.is_dir ? "Folder" : Z(t.size)}
                        </div>
                      </div>
                      <div style="display:flex;gap:6px;justify-content:flex-end">
                        ${e.inTrash && e.onRestore ? M`<button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => e.onRestore?.(t)}>Restore</button>` : F}
                        <button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => e.onDelete(t)}>
                          ${e.inTrash ? "Purge" : "Delete"}
                        </button>
                      </div>
                    </div>
                  `)}
              </div>
            ` : M`
              <div class="ha-glass-card">
                ${si(n, [
		{
			key: "name",
			label: "Name",
			render: (t) => M`
                        <button style="border:none;background:none;color:inherit;font:inherit;font-weight:600;cursor:pointer;padding:0" @click=${() => e.onOpenItem(t)}>
                          ${t.is_dir ? "📁" : "📄"} ${t.name}
                        </button>
                      `
		},
		{
			key: "type",
			label: "Type",
			render: (e) => Y(e.is_dir ? "Folder" : "File", e.is_dir ? "accent" : "neutral")
		},
		{
			key: "size",
			label: "Size",
			render: (e) => e.is_dir ? "—" : Z(e.size)
		},
		{
			key: "act",
			label: "Actions",
			render: (t) => M`
                        <div style="display:flex;gap:6px">
                          ${e.inTrash && e.onRestore ? M`<button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => e.onRestore?.(t)}>Restore</button>` : F}
                          <button class="ha-ui-btn" style="padding:4px 9px;font-size:0.74rem" @click=${() => e.onDelete(t)}>${e.inTrash ? "Purge" : "Delete"}</button>
                        </div>
                      `
		}
	], (t) => M`
                    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px" @click=${() => e.onOpenItem(t)}>
                      <strong>${t.is_dir ? "📁" : "📄"} ${t.name}</strong>
                      <span style="font-size:0.78rem;color:var(--muted)">${t.is_dir ? "Folder" : Z(t.size)}</span>
                    </div>
                  `)}
              </div>
            `}
    </div>
  `;
}
// \0@oxc-project+runtime@0.163.0/helpers/esm/decorate.js
function Q(e, t, n, r) {
	var i = arguments.length, a = i < 3 ? t : r === null ? r = Object.getOwnPropertyDescriptor(t, n) : r, o;
	if (typeof Reflect == "object" && typeof Reflect.decorate == "function") a = Reflect.decorate(e, t, n, r);
	else for (var s = e.length - 1; s >= 0; s--) (o = e[s]) && (a = (i < 3 ? o(a) : i > 3 ? o(t, n, a) : o(t, n)) || a);
	return i > 3 && a && Object.defineProperty(t, n, a), a;
}
// panel/src/index.ts
var ui = class extends W {
	constructor(...e) {
		super(...e), this._tab = "drive", this._sysTab = "config", this._entries = [], this._entryId = "", this._path = "/", this._items = [], this._trash = [], this._viewMode = "grid", this._query = "", this._preview = null, this._busy = !1, this._loaded = !1, this._msg = "", this._err = "", this._about = {
			subTab: "overview",
			readmeSectionId: q.readmeSections[0]?.id ?? "overview"
		}, this._cfg = { values: {} };
	}
	willUpdate(e) {
		e.has("hass") && this.hass && !this._loaded && !this._busy && this._loadEntries();
	}
	async _api(e, t) {
		if (!this.hass) throw Error("No Home Assistant session");
		let n = await this.hass.fetchWithAuth(e, t), r = await n.json().catch(() => ({}));
		if (!n.ok) throw Error(r.error || `HTTP ${n.status}`);
		return r;
	}
	async _loadEntries() {
		this._busy = !0;
		try {
			let e = await this._api("/api/rclone_backup/entries");
			this._entries = e.entries ?? [], this._entries.length && !this._entryId && (this._entryId = this._entries[0].entry_id), this._entryId && await this._loadDir("/");
		} catch (e) {
			this._err = e instanceof Error ? e.message : String(e);
		} finally {
			this._loaded = !0, this._busy = !1;
		}
	}
	async _loadDir(e) {
		if (this._entryId) {
			this._busy = !0, this._path = e;
			try {
				let t = await this._api(`/api/rclone_backup/${this._entryId}/list?path=${encodeURIComponent(e)}`);
				this._items = t.items ?? [];
			} catch (e) {
				this._err = e instanceof Error ? e.message : String(e);
			} finally {
				this._busy = !1;
			}
		}
	}
	async _loadTrash() {
		if (this._entryId) {
			this._busy = !0;
			try {
				let e = await this._api(`/api/rclone_backup/${this._entryId}/trash`);
				this._trash = e.items ?? [];
			} catch (e) {
				this._err = e instanceof Error ? e.message : String(e);
			} finally {
				this._busy = !1;
			}
		}
	}
	async _newFolder() {
		let e = globalThis.prompt?.("New folder name:");
		if (!e?.trim() || !this._entryId) return;
		let t = `${this._path.replace(/\/$/, "")}/${e.trim()}`;
		await this._api(`/api/rclone_backup/${this._entryId}/mkdir`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ path: t })
		}), this._msg = `Created folder ${e.trim()}`, await this._loadDir(this._path);
	}
	async _upload(e) {
		if (this._entryId) {
			this._busy = !0;
			try {
				for (let t of Array.from(e)) {
					let e = new FormData();
					e.append("file", t), await this._api(`/api/rclone_backup/${this._entryId}/upload?dir=${encodeURIComponent(this._path)}`, {
						method: "POST",
						body: e
					});
				}
				this._msg = `Uploaded ${e.length} file(s).`, await this._loadDir(this._path);
			} catch (e) {
				this._err = e instanceof Error ? e.message : String(e);
			} finally {
				this._busy = !1;
			}
		}
	}
	async _delete(e, t) {
		if (!this._entryId) return;
		let n = e.path || `${this._path.replace(/\/$/, "")}/${e.name}`, r = t ? `/api/rclone_backup/${this._entryId}/trash/delete` : `/api/rclone_backup/${this._entryId}/delete`;
		await this._api(r, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ path: n })
		}), this._msg = t ? `Permanently deleted ${e.name}` : `Moved ${e.name} to Trash`, t ? await this._loadTrash() : await this._loadDir(this._path);
	}
	async _restore(e) {
		this._entryId && (await this._api(`/api/rclone_backup/${this._entryId}/trash/restore`, {
			method: "POST",
			headers: { "Content-Type": "application/json" },
			body: JSON.stringify({ path: e.path || e.name })
		}), this._msg = `Restored ${e.name}`, await this._loadTrash());
	}
	_openSystem(e = "config") {
		this._tab = "system", this._sysTab = e, e === "config" && this.hass && !this._cfg.entries && !this._cfg.loading && this._loadConfig(), e === "about" && this._about.subTab === "issues" && !this._about.issues && !this._about.issuesLoading && this._loadIssues();
	}
	async _loadConfig(e) {
		if (this.hass) {
			this._cfg = {
				...this._cfg,
				loading: !0,
				error: "",
				savedMsg: ""
			};
			try {
				this._cfg = {
					...this._cfg,
					...await ei(this.hass, q.domain, e)
				};
			} catch (e) {
				this._cfg = {
					...this._cfg,
					loading: !1,
					error: e instanceof Error ? e.message : String(e)
				};
			}
		}
	}
	async _saveConfig() {
		let e = this._cfg.flow?.flow_id;
		if (this.hass && e) {
			this._cfg = {
				...this._cfg,
				saving: !0,
				error: "",
				savedMsg: ""
			};
			try {
				await ti(this.hass, e, this._cfg.values), this._cfg = {
					...this._cfg,
					saving: !1,
					savedMsg: "Options saved."
				};
			} catch (e) {
				this._cfg = {
					...this._cfg,
					saving: !1,
					error: e instanceof Error ? e.message : String(e)
				};
			}
		}
	}
	async _loadIssues() {
		this._about = {
			...this._about,
			issuesLoading: !0,
			issuesError: ""
		};
		try {
			this._about = {
				...this._about,
				issues: await sr(q.githubRepo),
				issuesLoading: !1
			};
		} catch (e) {
			this._about = {
				...this._about,
				issuesLoading: !1,
				issuesError: e instanceof Error ? e.message : String(e)
			};
		}
	}
	render() {
		let e = [{
			id: "drive",
			label: "Drive",
			icon: N`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z"/></svg>`
		}, {
			id: "trash",
			label: "Trash",
			badge: this._trash.length || void 0,
			icon: N`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z"/></svg>`
		}], t = N`<svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96z"/></svg>`;
		return M`
      ${sn({
			host: this,
			title: "Rclone Cloud Drive",
			icon: t,
			showBack: this._tab !== "drive",
			onBack: () => this._tab = "drive",
			actions: M`
          ${this._entries.length > 1 ? M`
                <select class="ha-cfg-select" style="width:auto;padding:5px 10px" .value=${this._entryId} @change=${(e) => {
				this._entryId = e.target.value, this._loadDir("/");
			}}>
                  ${this._entries.map((e) => M`<option value=${e.entry_id}>${e.title || e.remote_name || e.entry_id}</option>`)}
                </select>
              ` : F}
          <button class="ha-icon-btn" ?disabled=${this._busy} title="Refresh" aria-label="Refresh" @click=${() => this._tab === "trash" ? this._loadTrash() : this._loadDir(this._path)}>
            <svg class=${this._busy ? "ha-spin" : ""} width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M17.65 6.35A7.958 7.958 0 0 0 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08A5.99 5.99 0 0 1 12 18c-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z"/></svg>
          </button>
        `
		})}
      <div class="ha-content">
        ${this._loaded ? !this._entries.length && this._tab !== "system" ? X({
			title: "No Rclone Remotes",
			subtitle: "Configure Rclone Backup in Home Assistant Settings."
		}) : this._tab === "drive" || this._tab === "trash" ? li({
			items: this._tab === "trash" ? this._trash : this._items,
			inTrash: this._tab === "trash",
			currentPath: this._path,
			viewMode: this._viewMode,
			query: this._query,
			busy: this._busy,
			onViewMode: (e) => this._viewMode = e,
			onQuery: (e) => this._query = e,
			onNavigate: (e) => void this._loadDir(e),
			onOpenItem: (e) => {
				if (e.is_dir && this._tab === "drive") {
					let t = e.path || `${this._path.replace(/\/$/, "")}/${e.name}`;
					this._loadDir(t);
				} else e.is_dir || (this._preview = e);
			},
			onDelete: (e) => void this._delete(e, this._tab === "trash"),
			onRestore: this._tab === "trash" ? (e) => void this._restore(e) : void 0,
			onNewFolder: this._tab === "drive" ? () => void this._newFolder() : void 0,
			onUpload: this._tab === "drive" ? (e) => void this._upload(e) : void 0
		}) : M`
                  <div class="ha-subtabs">
                    <button class="ha-subtab ${this._sysTab === "config" ? "active" : ""}" @click=${() => this._openSystem("config")}>Integration Config</button>
                    <button class="ha-subtab ${this._sysTab === "about" ? "active" : ""}" @click=${() => this._openSystem("about")}>About & README</button>
                  </div>
                  ${this._sysTab === "config" ? ni(q.domain, this._cfg, (e, t) => this._cfg = {
			...this._cfg,
			values: {
				...this._cfg.values,
				[e]: t
			}
		}, () => void this._saveConfig(), (e) => void this._loadConfig(e), this) : cr(q, this._about, (e) => {
			this._about = {
				...this._about,
				...e
			}, e.subTab === "issues" && !this._about.issues && !this._about.issuesLoading && this._loadIssues();
		}, () => void this._loadIssues())}
                ` : rr(4, 96)}
      </div>
      ${cn(e, this._tab === "system" ? "drive" : this._tab, (e) => {
			this._tab = e, e === "trash" && this._loadTrash();
		}, "Cloud Drive sections", {
			active: this._tab === "system",
			label: "Config & About",
			onClick: () => this._openSystem(this._sysTab)
		})}
      ${ar({
			open: !!this._preview,
			title: this._preview?.name || "File",
			onClose: () => this._preview = null,
			body: M`
          <div style="font-size:0.86rem;color:var(--muted)">
            Size: ${Z(this._preview?.size)}<br />
            Path: <code>${this._preview?.path || `${this._path}/${this._preview?.name ?? ""}`}</code>
          </div>
        `,
			footer: this._preview ? M`
              <a
                class="ha-ui-btn primary"
                href=${`/api/rclone_backup/${this._entryId}/file?path=${encodeURIComponent(this._preview.path || `${this._path.replace(/\/$/, "")}/${this._preview.name}`)}`}
                target="_blank"
                rel="noopener noreferrer"
              >
                Download ↗
              </a>
            ` : void 0
		})}
      ${ci(this._err || this._msg, this._err ? "err" : "ok", void 0, void 0, () => {
			this._err = "", this._msg = "";
		})}
    `;
	}
}, $ = (ui.styles = [
	rn,
	an,
	tr,
	ii,
	or,
	dr
], ui);
Q([G({ attribute: !1 })], $.prototype, "hass", void 0), Q([K()], $.prototype, "_tab", void 0), Q([K()], $.prototype, "_sysTab", void 0), Q([K()], $.prototype, "_entries", void 0), Q([K()], $.prototype, "_entryId", void 0), Q([K()], $.prototype, "_path", void 0), Q([K()], $.prototype, "_items", void 0), Q([K()], $.prototype, "_trash", void 0), Q([K()], $.prototype, "_viewMode", void 0), Q([K()], $.prototype, "_query", void 0), Q([K()], $.prototype, "_preview", void 0), Q([K()], $.prototype, "_busy", void 0), Q([K()], $.prototype, "_loaded", void 0), Q([K()], $.prototype, "_msg", void 0), Q([K()], $.prototype, "_err", void 0), Q([K()], $.prototype, "_about", void 0), Q([K()], $.prototype, "_cfg", void 0), $ = Q([lt("rclone-drive-panel")], $);
export { $ as RcloneDrivePanel };
