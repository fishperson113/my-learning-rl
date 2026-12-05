shader_type canvas_item;
render_mode unshaded, blend_disabled;
uniform sampler2D scene : hint_screen_texture, repeat_disable, filter_nearest;
uniform sampler2D palette : repeat_disable, filter_nearest;
uniform float strength : hint_range(0.0,1.0) = 0.66;
uniform bool linear_canvas = false;

void fragment() {
	vec3 col = texture(scene, SCREEN_UV).rgb;
	vec3 srgb = linear_canvas ? mix(12.92 * col, 1.055 * pow(max(col,vec3(0.0)),vec3(1.0/2.4)) - 0.055, step(vec3(0.0031308),col)) : col;
	vec3 idx = round(clamp(srgb,0.0,1.0)*31.0);
	vec2 uv = (vec2(idx.b*32.0+idx.r,idx.g)+0.5)/vec2(1024.0,32.0);
	vec3 pigment = texture(palette,uv).rgb;
	// Keep the hue of translucent qi, blue projectiles and violet calamity accents.
	float cool_accent = smoothstep(0.015,0.13,max(srgb.b,srgb.g)-srgb.r)
	                  * smoothstep(0.0,0.12,srgb.b-srgb.r+0.025);
	float bright = smoothstep(0.38,0.82,max(srgb.g,srgb.b));
	vec3 result = mix(srgb,pigment,strength*(1.0-0.72*cool_accent*bright));
	if (linear_canvas) {
		result = mix(result/12.92,pow((result+0.055)/1.055,vec3(2.4)),step(vec3(0.04045),result));
	}
	COLOR = vec4(result,1.0);
}
