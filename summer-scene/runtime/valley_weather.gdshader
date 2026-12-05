shader_type canvas_item;
render_mode unshaded;

uniform sampler2D rain_field : filter_nearest, repeat_disable;
uniform vec2 grid;
uniform vec2 view_size;
uniform vec2 world_offset;
uniform float tile;
uniform int front = -1;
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
    float haze = .5+.5*sin(world.x*.42+world.y*.28+clock_ticks*.12);
    if (front==7) {
        vec2 falling = world*1.6-vec2(time*.26+.24*sin(time+world.y),time*.66);
        float flake = 1.-smoothstep(.03,.105,length(fract(falling)-vec2(.24+.5*hash(floor(falling)),.5)));
        pigment = mix(pigment,vec3(.88,.94,.93),.35+.65*flake);
        alpha = max(alpha,.07+.75*flake);
    } else if (front==4 || front==1) {
        pigment = mix(pigment,vec3(.69,.76,.73),front==4 ? .74 : .18);
        alpha = max(alpha,(front==4 ? .19 : .08)+.10*haze);
    } else if (front==6) {
        pigment = mix(pigment,vec3(.90,.64,.32),.5);
        alpha = max(alpha,.07+haze*.03);
    } else if (front==5) {
        vec2 sweep=world*vec2(.5,2.)-vec2(time*.8,0.);
        float w=(1.-smoothstep(.015,.07,abs(fract(sweep.y)-.5)))*smoothstep(.3,.8,fract(sweep.x))*step(.85,hash(floor(sweep)));
        alpha=max(alpha,w*.46); pigment=mix(pigment,vec3(.81,.82,.64),w);
    } else if (front==3) {
        float flash = 1.-smoothstep(.0,.30,mod(clock_ticks,11.));
        pigment=mix(pigment,vec3(.70,.78,.89),flash*.52); alpha=max(alpha,.23);
    }
    COLOR = vec4(pigment,alpha*float(all(greaterThanEqual(world,vec2(0.))) && all(lessThan(world,grid))));
}
