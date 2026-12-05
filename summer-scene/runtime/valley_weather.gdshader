shader_type canvas_item;
render_mode unshaded;

uniform sampler2D rain_field : filter_nearest, repeat_disable;
uniform vec2 grid;
uniform vec2 view_size;
uniform vec2 world_offset;
uniform float tile;
uniform float daylight;
uniform float clock_ticks;

float hash(vec2 p) {
    return fract(sin(dot(p, vec2(12.9898,78.233))) * 4375.5453);
}

void fragment() {
    vec2 world = (UV * view_size + world_offset) / tile;
    // Feather the edge of a shower across the last tile of its footprint.
    float wet = 0.0;
    for (int y=0; y<2; y++) {
        for (int x=0; x<2; x++) {
            vec2 corner = vec2(float(x), float(y));
            vec2 weight = mix(1.0-fract(world-.5), fract(world-.5), corner);
            wet += weight.x*weight.y*texture(rain_field,(floor(world-.5)+corner+.5)/grid).r;
        }
    }
    float night = (1.0-smoothstep(.06,.75,daylight));
    vec2 p = world * vec2(1.6,1.0);
    p.x -= world.y*.18;
    float time = clock_ticks*.72;
    vec2 lane = vec2(floor(p.x), floor(p.y-time));
    float dx = abs(fract(p.x)-mix(.12,.88,hash(lane)));
    float streak = (1.0-smoothstep(.015,.07,dx))*(1.0-smoothstep(.015,.34,fract(p.y-time)));
    vec2 cell = floor(world);
    float cycle = fract(time*.8 + hash(cell));
    vec2 at = fract(world)-vec2(.25+.5*hash(cell+7.),.25+.5*hash(cell+13.));
    float ripple = (1.0-smoothstep(.018,.07,abs(length(at*vec2(1.,2.4))-cycle*.24))) * (1.0-cycle);
    float drops = clamp(wet*(streak*.85+ripple*.55),0.,1.);
    float shade = .42*night+.15*wet;
    float alpha = shade+(1.-shade)*drops;
    vec3 pigment = mix(vec3(.075,.12,.25),vec3(.67,.86,.90),drops/max(.001,alpha));
    COLOR = vec4(pigment,alpha*float(all(greaterThanEqual(world,vec2(0.))) && all(lessThan(world,grid))));
}
