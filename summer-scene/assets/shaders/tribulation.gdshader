shader_type canvas_item;
render_mode unshaded;

uniform vec4 edge_color : source_color = vec4(0.70, 0.55, 1.0, 1.0);
uniform float progress : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 pixel_uv = (floor(UV * vec2(32.0, 64.0)) + 0.5) / vec2(32.0, 64.0);
	float line = mix(0.7, 0.32, pixel_uv.y) + 0.17 * (fract(pixel_uv.y * 4.0) - 0.5);
	float distance_to_line = abs(pixel_uv.x - line);
	float edge = 1.0 - step(0.082, distance_to_line);
	float white_core = 1.0 - step(0.034, distance_to_line);
	float opacity = edge * (1.0 - smoothstep(0.15, 1.0, progress));
	COLOR = vec4(mix(edge_color.rgb, vec3(1.0), white_core), opacity * edge_color.a);
}
