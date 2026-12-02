shader_type canvas_item;
render_mode unshaded;

// Continuous terrain weights from the replay. Quantize only the finished surface.
uniform sampler2D habitats : filter_linear, repeat_disable;
uniform sampler2D meadow : source_color, filter_nearest, repeat_enable;
uniform sampler2D landscape : filter_linear, repeat_disable;
uniform vec2 map_size;
uniform float world_seconds;
uniform vec2 view_origin;
uniform vec2 view_extent;

float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(.1031,.1030,.0973));
    q += dot(q, q.yzx + 33.33);
    return fract((q.x + q.y) * q.z);
}
float noise(vec2 p) {
    vec2 i = floor(p), f = smoothstep(vec2(0), vec2(1), fract(p));
    return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
               mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);
}
void fragment() {
    vec2 cell = view_origin + UV * view_extent;
    vec2 p = floor(cell * 24.);
    float grain = noise(p * .18);
    float drift = noise(p * .052);
    vec3 weights = texture(habitats, (p+.5) / (24. * map_size)).rgb;
    float water = weights.r + (drift-.5)*.24 + (grain-.5)*.09;
    float rock = weights.g + (drift-.5)*.40;
    // A short travelling gust crosses the valley, with long quiet intervals.
    float gust_clock = mod(world_seconds + cell.x*.09 - cell.y*.045, 14.);
    float gust = smoothstep(.0,1.3,gust_clock) * (1.-smoothstep(2.4,4.0,gust_clock));
    vec2 bend = vec2(floor(gust*(.6 + noise(p*.085)*1.6)),0.);
    vec3 grass = texture(meadow, (p+.5+bend)/256.).rgb;
    vec2 soil = texture(landscape, cell / map_size).rg;
    grass *= mix(vec3(1.), vec3(.68,.82,.67), smoothstep(.1,.9,soil.r+(grain-.5)*.12));
    vec3 yard = grain > .60 ? vec3(.72,.64,.44) : vec3(.66,.59,.40);
    grass = mix(grass, yard, smoothstep(.12,.8,soil.g+(drift-.5)*.30));
    vec3 color = grass;
    if (rock > .36) {
        float strata = noise(p * vec2(.09,.18)) + (grain-.5)*.35;
        color = strata > .57 ? vec3(.52,.55,.46) : vec3(.43,.48,.42);
        if (strata < .39) color = vec3(.36,.42,.39);
        if (rock < .53 && grain < .65) color = grass * .91;
    }
    if (water > .36) {
        color = grain > .56 ? vec3(.64,.61,.42) : vec3(.53,.55,.36);
        if (water > .46) color = vec3(.39,.58,.46);
        if (water > .54) {
            // Keep the shoreline pinned; only surface highlights travel downstream.
            vec2 flow = p - vec2(0.,3.6*world_seconds) + vec2(3.*sin(cell.y*.23),0.);
            float ripples = noise(flow * vec2(.10,.61));
            color = vec3(.23,.46,.42);
            if (drift > .54) color += vec3(.025,.032,.023);
            if (ripples > .78) color += vec3(.13,.14,.095);
        }
    }
    // Bank plants and stones share an anchor so clusters follow the shore at every zoom.
    vec2 patch = floor(p / 12.);
    float pick = hash(patch + 17.);
    vec2 foot = patch * 12. + vec2(4.+floor(pick*4.),8.);
    float bank = texture(habitats, foot / (24. * map_size)).r;
    vec2 d = p-foot;
    if (bank > .20 && bank < .58 && pick > .24) {
        float height = -d.y;
        float blade = abs(d.x + floor(height*(.44 - .28*gust)));
        float stem = abs(d.x-1.-floor(height*.26));
        if (height >= 0. && ((height < 5. && blade < 1.) || (height < 7. && stem < 1.) ||
                (height < 3. && abs(d.x-3.+height) < 1.))) color = vec3(.35,.43,.21);
        if (height >= 4. && height < 7. && stem < 1.) color = vec3(.79,.74,.49);
        if (height >= 2. && height < 5. && blade < 1.) color = vec3(.63,.68,.34);
    } else if (bank > .31 && bank < .68 && pick < .22) {
        if (abs(d.x)*.43 + abs(d.y)*.85 < 1.8) {
            color = d.y >= 0. ? vec3(.39,.43,.37) : vec3(.66,.67,.53);
        }
    }
    if (weights.b + (grain-.5)*.22 > .48) {
        color = grain > .64 ? vec3(.72,.63,.44) : vec3(.65,.56,.39);
    }
    COLOR = vec4(color, 1.);
}
