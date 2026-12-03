shader_type canvas_item;
render_mode unshaded;

uniform sampler2D masks : filter_nearest, repeat_disable;
uniform int shape : hint_range(0, 2) = 0;
uniform float phase : hint_range(0.0, 1.0) = 0.0;
uniform vec4 edge_color : source_color = vec4(0.82, 0.47, 0.27, 1.0);
uniform vec4 core_color : source_color = vec4(1.0, 0.91, 0.65, 1.0);
varying vec4 tint;

void vertex() {
    tint = COLOR;
}

void fragment() {
    float growth = shape == 2 ? 1.0 - 0.6 * pow(1.0 - phase, 2.0) : 0.58 + 0.42 * min(1.0, phase * 3.0);
    vec2 local = (UV - 0.5) / growth + 0.5;
    vec2 px = clamp(floor(local * 48.0), vec2(0.0), vec2(47.0)) + 0.5;
    vec3 mask = texture(masks, (px + vec2(float(shape) * 48.0, 0.0)) / vec2(144.0, 48.0)).rgb;
    float coverage = float(all(greaterThanEqual(local, vec2(0.0))) && all(lessThan(local, vec2(1.0))));
    float fade = clamp((mask.b - max(0.0, phase - 0.33) / 0.67) / 0.14, 0.0, 1.0);
    vec4 color = mix(edge_color, core_color, mask.g * (1.0 - 0.45 * phase));
    COLOR = vec4(color.rgb, color.a * mask.r * fade * coverage) * tint;
}
