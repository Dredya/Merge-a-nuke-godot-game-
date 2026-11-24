extends RefCounted

## Shared compact number formatter (1.5K, 32.8M, ... Dc, then 1.00e36).
## Load with preload(), not class_name or an autoload, so --script tools can use it.

const SUFFIXES := ["", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc"]


static func format(value: float) -> String:
	if value >= 1.0e36:
		# Godot's % operator has no %e, so build the mantissa and exponent by hand.
		var e := int(floor(log(value) / log(10.0)))
		var m := value / pow(10.0, e)
		if m >= 9.995:
			m /= 10.0
			e += 1
		return "%.2fe%d" % [m, e]
	var v := value
	var idx := 0
	while v >= 1000.0 and idx < SUFFIXES.size() - 1:
		v /= 1000.0
		idx += 1
	if idx == 0:
		return str(int(v))
	if v < 10.0:
		return _trim_decimal("%.2f%s" % [v, SUFFIXES[idx]])
	if v < 100.0:
		return _trim_decimal("%.1f%s" % [v, SUFFIXES[idx]])
	return "%.0f%s" % [v, SUFFIXES[idx]]


static func _trim_decimal(text: String) -> String:
	var suffix := ""
	for i in range(text.length()):
		var ch := text.substr(i, 1)
		if ch < "0" or ch > "9":
			if ch == ".":
				continue
			suffix = text.substr(i)
			text = text.substr(0, i)
			break
	text = text.rstrip("0").rstrip(".")
	return text + suffix
