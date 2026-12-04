shader_type canvas_item;
render_mode unshaded;
uniform ivec4 carried_slots = ivec4(-1);
uniform float phase;
uniform float seconds;
uniform vec4 clip_box;
uniform vec2 atlas_tiles;
varying vec2 screen_position;
varying float hidden;
varying float damaged;

void vertex() {
    float meta = round(INSTANCE_CUSTOM.z);
    vec2 travel = vec2(mod(meta, 3.), mod(floor(meta/3.),3.)) - 1.;
    if (COLOR.a > .5) travel += round((COLOR.rg * 2. - 1.) * 16.) / 16.;
    float doors = floor(meta/9.);
    float pose = floor(doors/8.);
    damaged = mod(floor(doors/4.), 2.);
    doors = mod(doors,4.);
    hidden = float(any(equal(ivec4(INSTANCE_ID), carried_slots)) || (mod(doors, 2.) > .5 && phase <= .30) || (doors >= 2. && phase >= .70));
    vec2 texture_cell = vec2(mod(INSTANCE_CUSTOM.x, atlas_tiles.x), floor(INSTANCE_CUSTOM.x/atlas_tiles.x));
    float frames = mod(INSTANCE_CUSTOM.y, 32.);
    float fps = floor(INSTANCE_CUSTOM.y / 32.);
    float frame = mod(floor(seconds*fps + floor(INSTANCE_CUSTOM.w)),frames);
    if (fps == 31.) frame = min(floor(phase * frames), frames-1.);
    UV.y = 1.0 - UV.y;
    UV = (texture_cell + vec2(frame, 0.) + UV) / atlas_tiles;
    float side = fract(INSTANCE_CUSTOM.w) * 8.;
    // Deform around the feet so variants retain their own coat and direction.
    float squash = 0.;
    if (pose == 1.) {
        squash = -.13 * (smoothstep(0., .24, phase) - smoothstep(.24, .42, phase))
                 + .07 * (smoothstep(.24, .42, phase) - smoothstep(.48, .68, phase))
                 - .08 * (smoothstep(.48, .68, phase) - smoothstep(.68, 1., phase));
    } else if (pose == 2.) {
        squash = -.10 * (smoothstep(.52, .66, phase) - smoothstep(.68, 1., phase));
    }
    VERTEX.x /= 1. + squash;
    VERTEX.y = .32 + (VERTEX.y - .32) * (1. + squash);
    VERTEX = (VERTEX + vec2(0.,-.3125)) * side + travel * (pose == 3. ? smoothstep(.06,.86,phase) : phase);
    screen_position = (MODEL_MATRIX * vec4(VERTEX,0.,1.)).xy;
}
void fragment() {
    if (hidden > .5 || any(lessThan(screen_position,clip_box.xy)) ||
            any(greaterThanEqual(screen_position,clip_box.zw))) discard;
    COLOR = texture(TEXTURE,UV);
    COLOR.rgb *= mix(vec3(1.),vec3(.63,.53,.47),damaged);
}
