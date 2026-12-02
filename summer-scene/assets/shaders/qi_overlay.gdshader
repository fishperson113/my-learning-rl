shader_type canvas_item;
render_mode unshaded;

uniform sampler2D field_map : filter_nearest, repeat_disable;
uniform vec2 grid_size = vec2(12.0, 12.0);
uniform float overlay_opacity : hint_range(0.0, 1.0) = 0.66;
uniform vec4 bands = vec4(0.25, 0.27, 0.29, 0.44);
uniform vec4 depleted_color : source_color = vec4(0.12, 0.23, 0.31, 1.0);
uniform vec4 rich_color : source_color = vec4(0.24, 0.87, 0.72, 1.0);

void fragment() {
	vec2 cell = clamp(floor(UV * grid_size), vec2(0.0), grid_size - 1.0);
	float local_qi = texture(field_map, (cell + 0.5) / grid_size).r;
	float band = dot(step(bands, vec4(local_qi)), vec4(0.25));
	vec2 inner = fract(UV * grid_size);
	float grid = step(0.11, inner.x) * step(0.11, inner.y);
	vec3 ink = mix(depleted_color.rgb, rich_color.rgb, band);
	COLOR = vec4(mix(vec3(0.09, 0.17, 0.18), ink, grid), overlay_opacity * mix(0.70, 0.60 + band * 0.36, grid));
}
