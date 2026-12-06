shader_type canvas_item;
render_mode unshaded;

uniform sampler2D rain_field : filter_nearest, repeat_disable;
uniform vec2 grid;
uniform vec2 view_size;
uniform vec2 world_offset;
uniform float tile;
uniform int front = -1;
uniform float daylight;
uniform float strength = 1.;
uniform vec2 centre;
uniform vec2 front_wind = vec2(1.,0.);
uniform vec2 bolt;
uniform float surge;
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
    // A small contact glint precedes the expanding ring at the same point.
    float radial = length(at*vec2(1.,2.4));
    float contact = (1.-smoothstep(.018,.065,radial))*(1.-smoothstep(.03,.18,cycle));
    float ring_phase = smoothstep(.08,1.,cycle);
    float ripple = contact + (1.-smoothstep(.018,.055,abs(radial-ring_phase*.30)))
                   *smoothstep(.08,.20,cycle)*(1.-ring_phase);
    if (front==3) { wet *= strength; }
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
        float height = bolt.y-world.y;
        float spine = bolt.x + .15*sin(height*6.) + .09*sin(height*13.) + height*.13;
        float arc = (1.-smoothstep(.025,.08,abs(world.x-spine))) * step(0.,height)*step(height,5.);
        float glow = surge * (arc + .24*exp(-distance(world,bolt)*.7));
        pigment=mix(pigment,vec3(.88,.93,1.),min(1.,glow*1.8));
        alpha=max(alpha,.24*strength+glow*.8);
    } else if (front==8 || front==9) {
        vec2 drift = world*vec2(1.2,2.0)-time*(front_wind*(1.4+strength)+vec2(0.,.24));
        drift.y += .4*sin(drift.x*.58+time*.2);
        float grain = 1.-smoothstep(.05,.17,length((fract(drift)-vec2(hash(floor(drift))*.6+.2,.5))*vec2(.55,1.)));
        float banks = smoothstep(.15,.93,.5+.5*sin(drift.y*.64+.6*sin(drift.x*.45)));
        vec3 tint = front==8 ? vec3(.83,.90,.96) : vec3(.73,.48,.26);
        float veil = strength*(.11+.22*banks+.48*grain);
        pigment = mix(pigment,tint,veil/max(.001,veil+alpha));
        alpha = max(alpha,veil);
    }
    // Vapor spirals over the actual donor patch while energy is airborne.
    vec2 local = world-centre;
    float radius = length(local);
    float wisps = smoothstep(.63,1.,sin(radius*5.8 + atan(local.y,local.x+.0001)*2. + time*1.8));
    float vapor = strength * wisps * smoothstep(.25,1.,radius) * (1.-smoothstep(1.,3.5,radius));
    pigment = mix(pigment,vec3(.64,.83,.84),vapor*.38);
    alpha = max(alpha,.23*vapor);
    if (strength>0. && (front==8 || front==9 || front==3)) {
        // Layered coils widen upwards from the moving contact patch.
        float h = clamp(-local.y/(2.4+strength*2.8),0.,1.);
        float bend = h*(front_wind.x*.65+.36*sin(time*1.4+h*3.));
        float span = (.23+1.95*h)*(.52+.72*strength);
        float side = (local.x-bend)/span;
        float rim = (1.-smoothstep(.75,1.20,abs(side))) *
                    smoothstep(-.14,.08,-local.y)*(1.-smoothstep(.87,1.,h));
        float bands = .5+.5*sin(h*35.+side*2.8+time*4.5+.4*sin(side*4.));
        vec3 dust = front==9 ? mix(vec3(.31,.19,.13),vec3(.87,.68,.42),bands) :
                    mix(vec3(.33,.43,.52),vec3(.86,.92,.94),bands);
        float column = rim*(.25+.62*strength)*(.58+.42*bands);
        pigment = mix(pigment,dust,column/max(.001,column+alpha*(1.-column)));
        alpha += (1.-alpha)*column;
    }
    COLOR = vec4(pigment,alpha*float(all(greaterThanEqual(world,vec2(0.))) && all(lessThan(world,grid))));
}
