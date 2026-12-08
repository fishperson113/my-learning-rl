shader_type canvas_item;
render_mode unshaded;
uniform ivec4 carried_slots = ivec4(-1);
uniform sampler2D tree_fall : source_color, filter_nearest, repeat_disable;
varying vec2 fall_tile;
varying vec2 old_canopy;
uniform sampler2D seedlings : source_color, filter_nearest, repeat_disable;
uniform bool show_tree_lifecycle = true;
varying float young_age;
varying float crown_opacity;
varying float shedding;
varying float leaf_pattern;
uniform float phase;
uniform float stroke_phase;
varying float flood_alpha;
uniform float seconds;
uniform vec4 clip_box;
uniform vec2 atlas_tiles;
varying vec2 screen_position;
uniform sampler2D relief_art : source_color, filter_nearest, repeat_disable;
varying vec2 sprite_uv;
varying float root_tile;
varying float foliage_type;
varying vec2 secondary_offset;
varying float settling_load;
varying float hidden;
varying float damaged;

void vertex() {
    fall_tile = vec2(-1.);
    if (COLOR.a>.36 && COLOR.a<.48) {
        fall_tile = vec2(min(15.,floor((round(COLOR.g)+phase)*8.)), round(COLOR.r*32.));
    }
    leaf_pattern = mod(floor(INSTANCE_CUSTOM.w)+floor(INSTANCE_CUSTOM.x*.17),7.);
    shedding = float(show_tree_lifecycle && COLOR.a>.058 && COLOR.a<.075);
    old_canopy = vec2(-1.);
    if (COLOR.a>.03 && COLOR.a<.075) {
        float address = round(COLOR.r*255.) + 256.*round(COLOR.g*255.);
        float count = max(1., round(COLOR.b*255.));
        address += mod(floor(seconds*8. + floor(INSTANCE_CUSTOM.w)),count);
        old_canopy = vec2(mod(address,atlas_tiles.x),floor(address/atlas_tiles.x));
    }
    flood_alpha = 1.;
    if (COLOR.a>.08 && COLOR.a<.14) {
        flood_alpha = smoothstep(.86,1.86,round(COLOR.g)+phase);
    }
    if (COLOR.a>.15 && COLOR.a<.35) {
        float arrival = smoothstep(COLOR.r,COLOR.r+.055,stroke_phase);
        flood_alpha = COLOR.g>.5 ? arrival : 1.-arrival;
    }
    float meta = round(INSTANCE_CUSTOM.z);
    float road_step = COLOR.a>.55 && COLOR.a<.90 ? round((COLOR.a-.58)/.035) : -1.;
    vec2 travel = vec2(mod(meta, 3.), mod(floor(meta/3.),3.)) - 1.;
    vec2 corner = vec2(0.);
    if (road_step >= 0.) {
        vec2 second = vec2(mod(road_step,3.),floor(road_step/3.))-1.;
        corner = travel * (min(2.*phase,1.)-phase) + second * max(0.,2.*phase-1.);
    }
    if (COLOR.a > .51) travel += round((COLOR.rg * 2. - 1.) * 16.) / 16.;
    float doors = floor(meta/9.);
    float pose = floor(doors/8.);
    damaged = mod(floor(doors/4.), 2.);
    doors = mod(doors,4.);
    hidden = float(any(equal(ivec4(INSTANCE_ID), carried_slots)) || (mod(doors, 2.) > .5 && phase <= .30) || (doors >= 2. && phase >= .70));
    vec2 texture_cell = vec2(mod(INSTANCE_CUSTOM.x, atlas_tiles.x), floor(INSTANCE_CUSTOM.x/atlas_tiles.x));
    float frames = mod(INSTANCE_CUSTOM.y, 32.);
    float fps = floor(INSTANCE_CUSTOM.y / 32.);
    young_age = -1.;
    crown_opacity = 1.;
    float growth_scale = 1.;
    if (fps >= 32.) {
        bool flank = fps >= 80.;
        young_age = fps - (flank ? 80. : 32.) + phase;
        // Slots 72 and 73 mark the first two intervals of parent-linked dispersal.
        if (fps==72. || fps==73.) {
            young_age = fps-72.+phase;
            crown_opacity = smoothstep(1.46,1.96,young_age);
        }
        growth_scale = mix(.43,1.,smoothstep(0.,40.,young_age));
        if (flank) crown_opacity = smoothstep(16.,36.,young_age);
        if (!show_tree_lifecycle) {
            young_age = -1.;
            growth_scale = 1.;
            crown_opacity = 1.;
        }
        fps = frames > 1. ? 8. : 0.;
    }
    float frame = mod(floor(seconds*fps + floor(INSTANCE_CUSTOM.w)),frames);
    if (fps == 31.) frame = min(floor(phase * frames), frames-1.);
    UV.y = 1.0 - UV.y;
    sprite_uv = UV;
    foliage_type = (pose == 8. || pose == 13.) ? 1. : ((pose == 9. || pose == 14.) ? 2. : 0.);
    root_tile = pose == 8. ? 4. : (pose == 9. ? 5. : -1.);
    UV = (texture_cell + vec2(frame, 0.) + UV) / atlas_tiles;
    float side = fract(INSTANCE_CUSTOM.w) * 8.;
    // Deform around the feet so variants retain their own coat and direction.
    float squash = 0.;
    vec2 axis = vec2(cos(round(COLOR.b*8.)*.78539816), sin(round(COLOR.b*8.)*.78539816));
    // Sample the same secondary pose after a seek, pause or display-rate change.
    settling_load = float(pose == 10. || pose == 12.);
    float settle = sin(phase*6.2831853)*exp(-3.*phase)*(1.-phase);
    secondary_offset = settling_load>.5 || pose == 11. ? axis*settle*5. : vec2(0.);
    if (pose == 1.) {
        float spring = smoothstep(.20,.50,phase) - smoothstep(.52,.94,phase);
        float coil = smoothstep(0.,.17,phase) - smoothstep(.17,.34,phase);
        if (COLOR.b < .99) VERTEX += axis*(.46*spring-.07*coil)/side;
        VERTEX.y -= .085*spring;
        squash = -.13 * (smoothstep(0., .24, phase) - smoothstep(.24, .42, phase))
                 + .07 * (smoothstep(.24, .42, phase) - smoothstep(.48, .68, phase))
                 - .08 * (smoothstep(.48, .68, phase) - smoothstep(.68, 1., phase));
    } else if (pose == 2.) {
        float recoil = smoothstep(.46,.60,phase) - smoothstep(.64,.99,phase);
        if (COLOR.b < .99) VERTEX += axis*recoil*(.18+.10*(.32-VERTEX.y))/side;
        squash = -.10 * (smoothstep(.52, .66, phase) - smoothstep(.68, 1., phase));
    }
    if (pose == 4. || pose == 5.) {

        float evading = float(pose == 5.);
        float crest = mix(.18,.38,evading);
        float kick = smoothstep(0.,crest,phase) * (1.-smoothstep(crest,.92,phase));
        float rebound = (smoothstep(.52,.70,phase)-smoothstep(.70,1.,phase)) * (1.-evading);
        float weight = .32 - VERTEX.y;
        VERTEX += axis * weight * (.42*kick-.10*rebound);
        VERTEX.x += axis.x*.055*kick;
        VERTEX.y += weight * mix(.10,.22,evading)*kick;
    }
    if (pose == 6. || pose == 7. || pose == 12.) {
        float lift = smoothstep(0.,.32,phase)-smoothstep(.32,.54,phase);
        float contact = smoothstep(.34,.55,phase)-smoothstep(.62,.97,phase);
        float weight = .32-VERTEX.y;
        VERTEX.x += axis.x*weight*(.29*contact-.16*lift);
        VERTEX.y += weight*(pose == 6. ? .16*contact-.07*lift : .24*contact);
    }
    VERTEX.x /= 1. + squash;
    VERTEX.y = .32 + (VERTEX.y - .32) * (1. + squash);
    if (COLOR.a > .48 && COLOR.a < .51) {
        float arc = sin(phase*3.14159);
        float tilt = .67*arc*(travel.x >= 0. ? 1. : -1.);
        VERTEX = mat2(vec2(cos(tilt),sin(tilt)),vec2(-sin(tilt),cos(tilt)))*VERTEX;
        VERTEX.y -= .78*arc/max(side,.1);
    }
    VERTEX = (VERTEX + vec2(0.,-.3125)) * growth_scale * side + travel * (pose == 3. ? smoothstep(.06,.86,phase) : phase) + corner;
    screen_position = (MODEL_MATRIX * vec4(VERTEX,0.,1.)).xy;
}
uniform vec4 seasons;
uniform float snow_cover;
void fragment() {
    if (hidden > .5 || any(lessThan(screen_position,clip_box.xy)) ||
            any(greaterThanEqual(screen_position,clip_box.zw))) discard;
    vec2 sample_uv = UV;
    if (dot(secondary_offset,secondary_offset)>0.) {
        // The upper silhouette follows through while planted feet keep their atlas address.
        float influence = 1.-smoothstep(settling_load>.5 ? .60 : .48,.78,sprite_uv.y);
        vec2 pixel = clamp(floor(sprite_uv*64.-secondary_offset*influence),vec2(0.),vec2(63.));
        sample_uv = UV + ((pixel+.5)/64.-sprite_uv)/atlas_tiles;
    }
    COLOR = texture(TEXTURE,sample_uv);
    if (old_canopy.x >= 0.) {
        vec2 pixel = clamp(floor(sprite_uv*64.),vec2(0.),vec2(63.));
        vec4 prior = texture(TEXTURE,(old_canopy+(pixel+.5)/64.)/atlas_tiles);
        // Nearby leaves turn together; green first appears near the surviving branches.
        vec2 cluster = floor(pixel / 5.);
        float patch = fract(sin(dot(cluster,vec2(17.1,53.7))) * 1453.);
        float delay = .30*patch + .15*(1.-sprite_uv.y);
        float t = smoothstep(delay,delay+.55,phase);
        vec4 next = COLOR;
        // Amber precedes shedding, new foliage starts pale. Keep bark and endpoints intact.
        prior.rgb = mix(prior.rgb,vec3(.61,.46,.22),.48*t*max(0.,prior.a-next.a));
        next.rgb = mix(next.rgb,vec3(.56,.70,.37),.40*(1.-t)*max(0.,next.a-prior.a));
        float alpha = mix(prior.a,next.a,t);
        COLOR = vec4(mix(prior.rgb*prior.a,next.rgb*next.a,t)/max(alpha,.0001),alpha);
    }
    if (fall_tile.x >= 0.) {
        vec2 fall_pixel = fall_tile*64. + clamp(floor(sprite_uv*64.),vec2(0.),vec2(63.)) + .5;
        COLOR = texture(tree_fall,fall_pixel/vec2(textureSize(tree_fall,0)));
    }
    if (young_age>=0. && young_age<14.) {
        vec2 px = clamp(floor(sprite_uv*64.),vec2(0.),vec2(63.))+.5;
        float stage = smoothstep(0.,9.,young_age)*2.;
        vec4 s0 = texture(seedlings,(px+vec2(64.*floor(stage),0.))/vec2(192.,64.));
        vec4 s1 = texture(seedlings,(px+vec2(64.*ceil(stage),0.))/vec2(192.,64.));
        vec4 seed = mix(vec4(s0.rgb*s0.a,s0.a),vec4(s1.rgb*s1.a,s1.a),fract(stage));
        if (fall_tile.x>=0.) seed *= 1.-smoothstep(0.,15.,fall_tile.x);
        vec4 grown = mix(seed,vec4(COLOR.rgb*COLOR.a,COLOR.a),smoothstep(6.,14.,young_age));
        COLOR = vec4(grown.rgb/max(.0001,grown.a),grown.a);
    }
    if (shedding>.5) {
        vec2 pixel = floor(sprite_uv*64.);
        for (int i=0;i<5;i++) {
            float k = float(i);
            float u = clamp((phase-.055*k)/.75,0.,1.);
            vec2 origin = vec2(16.+k*7.,21.+5.*sin(k*2.+leaf_pattern));
            vec2 pos = floor(origin+vec2(5.*sin(k+leaf_pattern+u*5.)-5.*sin(k+leaf_pattern)+6.*u,25.*u*u+5.*u));
            vec2 d = pixel-pos;
            if (abs(d.x)<=1. && abs(d.y-.5*sign(sin(u*8.+k))*d.x)<1.2) {
                float opacity = smoothstep(0.,.12,u)*(1.-smoothstep(.72,1.,u));
                vec3 leaf = mix(vec3(.57,.35,.16),vec3(.86,.67,.32),step(0.,d.x));
                COLOR.rgb = mix(COLOR.rgb,leaf,opacity);
                COLOR.a = max(COLOR.a,opacity);
            }
        }
    }
    vec2 root_pixel = floor(sprite_uv*64.)-vec2(16.,31.);
    if (root_tile>=0. && all(greaterThanEqual(root_pixel,vec2(0.))) && all(lessThan(root_pixel,vec2(32.)))) {
        vec4 root = texture(relief_art,(vec2(root_tile*32.,0.)+root_pixel+.5)/vec2(192.,32.));
        if (young_age>=0.) root.a *= smoothstep(9.,24.,young_age);
        if (fall_tile.x >= 0.) root.a *= 1.-smoothstep(8.,15.,fall_tile.x);
        float alpha = root.a+COLOR.a*(1.-root.a);
        COLOR = vec4((root.rgb*root.a+COLOR.rgb*COLOR.a*(1.-root.a))/max(alpha,.001),alpha);
    }
    bool petals = COLOR.r > COLOR.g*1.12 && COLOR.b > COLOR.g*.91 && COLOR.r > .42;
    bool green_leaf = COLOR.g > COLOR.r*.88 && COLOR.g > COLOR.b*1.10;
    if (foliage_type > .5 && fall_tile.x < 0. && (green_leaf || petals)) {
        vec2 pixel = floor(sprite_uv*64.);
        vec2 cluster = floor((pixel+vec2(leaf_pattern,0.))/3.);
        float fleck = fract(sin(dot(cluster,vec2(23.1,57.3)))*4783.1);
        float v = dot(COLOR.rgb,vec3(.28,.57,.15));
        float leaf = smoothstep(.12,.64,v);
        vec3 spring = mix(vec3(.18,.34,.19),vec3(.72,.84,.38),leaf);
        if (petals || (fleck>.86 && leaf>.46 && foliage_type==1.)) spring = mix(vec3(.81,.53,.55),vec3(.98,.83,.76),leaf);
        vec3 summer = mix(vec3(.065,.21,.16),vec3(.32,.62,.28),leaf);
        vec3 autumn = mix(vec3(.29,.16,.11),mix(vec3(.88,.39,.12),vec3(.91,.65,.22),fleck),leaf);
        vec3 winter = mix(vec3(.18,.20,.23),vec3(.47,.46,.43),leaf);
        if (foliage_type==2.) {
            autumn = mix(summer,autumn,.45);
            winter = mix(summer,winter,.52);
        } else {
            COLOR.a *= 1.-seasons.w*smoothstep(.36,.62,fleck)*smoothstep(.16,.42,v)*.89;
        }
        COLOR.rgb = COLOR.rgb*(1.-dot(seasons,vec4(1.))) + spring*seasons.x
                  + summer*seasons.y + autumn*seasons.z + winter*seasons.w;
        COLOR.rgb = mix(COLOR.rgb,vec3(.78,.85,.82),snow_cover*.55*(1.-smoothstep(.12,.65,sprite_uv.y)));
    }
    COLOR.rgb *= mix(vec3(1.),vec3(.63,.53,.47),damaged);
    COLOR.a *= flood_alpha*crown_opacity;
}
