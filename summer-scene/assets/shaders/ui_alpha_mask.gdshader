shader_type canvas_item;

uniform sampler2D mask_texture : filter_nearest, repeat_disable;
uniform bool invert_mask = false;
varying vec4 modulation;

void vertex() {
	modulation = COLOR;
}

void fragment() {
	float mask_alpha = texture(mask_texture, UV).a;
	float opacity = invert_mask ? 1.0 - mask_alpha : mask_alpha;
	COLOR = texture(TEXTURE, UV) * modulation * vec4(1.0, 1.0, 1.0, opacity);
}
