shader_type canvas_item;
render_mode unshaded;

// Dual tiles are centred on simulation vertices, with TL/TR/BL/BR encoded in RGBA.
uniform sampler2D habitats : filter_nearest, repeat_disable;
uniform sampler2D pre_flood : filter_nearest, repeat_disable;
uniform bool paint_tip = false;
uniform vec2 tip_a;
uniform vec2 tip_b;
uniform vec2 tip_c;
uniform vec2 tip_range;
uniform float tip_radius;
uniform sampler2D prior_relief : filter_nearest, repeat_disable;
uniform sampler2D stroke_path : filter_linear, repeat_disable;
uniform vec4 stroke_area;
uniform float stroke_phase = -1.;
uniform sampler2D water_webs : filter_linear, repeat_enable;
uniform sampler2D river_channels : filter_linear, repeat_disable;
uniform sampler2D meadow : source_color, filter_nearest, repeat_enable;
uniform sampler2D micro_relief : filter_nearest, repeat_enable;
uniform float texture_depth : hint_range(0.,1.) = 1.;
uniform sampler2D ground_flora : source_color, filter_nearest, repeat_disable;
uniform sampler2D shore_lotus : source_color, filter_nearest, repeat_disable;
uniform sampler2D landscape : filter_nearest, repeat_disable;
uniform sampler2D depleted : source_color, filter_nearest, repeat_disable;
uniform sampler2D ground_stress : filter_nearest, repeat_disable;
uniform sampler2D prior_stress : filter_nearest, repeat_disable;
uniform float stress_phase = 1.;
uniform sampler2D dual_edges : filter_nearest, repeat_disable;
uniform bool has_ground_stress = false;
uniform sampler2D relief_art : source_color, filter_nearest, repeat_disable;
uniform sampler2D relief : filter_nearest, repeat_disable;
uniform bool has_relief = false;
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
// Only overlapping edges catch light. Both masks travel downstream in channel space.
float water_crest(vec2 flow, float seconds) {
    vec2 primary = flow * vec2(.84,1.08);
    vec2 secondary = flow * vec2(1.12,.86) + seconds * vec2(-1.6,1.8);
    float overlap = min(texture(water_webs,(primary+.5)/128.).r,
                        texture(water_webs,(secondary+.5)/128.).g);
    return .44*step(.17,overlap) + .56*step(.64,overlap);
}

float edge_coverage(vec4 corners, float threshold, vec2 local) {
    float id = dot(step(vec4(threshold),corners), vec4(1.,2.,4.,8.));
    if (id == 0.) { return 0.; }
    if (id == 15.) { return 1.; }
    vec2 tile = vec2(mod(id,4.),floor(id/4.));
    return texture(dual_edges,(tile+(floor(local*24.)+.5)/24.)/4.).r;
}
vec4 corners_at(sampler2D layer, vec2 dual) {
    return floor(texture(layer,(floor(dual)+.5)/(map_size+1.))*255.+.5);
}
vec4 matching(vec4 ids, float kind) {
    return 1.-step(vec4(.5),abs(ids-kind));
}
float flood_reveal(vec2 cell) {
    vec2 q = clamp((cell-stroke_area.xy)/max(stroke_area.zw,vec2(1.)),vec2(0.),vec2(1.));
    float path_y = texture(stroke_path,vec2(q.x,.5)).r;
    float arrival = .13+.57*q.x+.25*abs(q.y-path_y);
    arrival += .025*(noise(cell*2.2)-.5);
    return smoothstep(arrival,arrival+.045,stroke_phase);
}
// Sample the shoreline in continuous map space, then snap the result to art pixels.
float shore(vec4 water, vec2 local) {
    return mix(mix(water.x,water.y,local.x),mix(water.z,water.w,local.x),local.y);
}
vec2 shore_dual(vec2 dual) {
    return dual+.32*(vec2(noise(dual*.79),noise(dual*.79+31.))-vec2(.5));
}
float tip_distance(vec2 p,vec2 a,vec2 b,float travel) {
    vec2 direction = b-a;
    float length_ab = length(direction);
    vec2 axis = direction/max(.0001,length_ab);
    return distance(p,a+axis*clamp(dot(p-a,axis),0.,min(length_ab,max(0.,travel))));
}
float tip_weight(vec2 cell) {
    float leg = distance(tip_a,tip_b);
    float travel = mix(tip_range.x,tip_range.y,stroke_phase)*(leg+distance(tip_b,tip_c));
    float dist = tip_distance(cell,tip_a,tip_b,travel);
    if (travel>=leg) dist=min(dist,tip_distance(cell,tip_b,tip_c,travel-leg));
    float painted = 1.-smoothstep(tip_radius-.18,tip_radius+.38,dist);
    // Settle the sub-cell antialiased fringe before the following simulation sample.
    return mix(painted,1.,smoothstep(.82,1.,stroke_phase));
}
float surface_water(vec2 dual) {
    vec2 uv = shore_dual(dual);
    float current = shore(matching(corners_at(habitats,uv),1.),fract(uv));
    if (stroke_phase<0.) return current;
    float old = shore(matching(corners_at(pre_flood,uv),1.),fract(uv));
    return mix(old,current,paint_tip ? tip_weight(dual-.5) : flood_reveal(dual-.5));
}
// First contact of a round fingertip with this patch, measured along one leg.
float brush_contact(vec2 patch, vec2 a, vec2 b) {
    vec2 delta = b-a;
    float span = length(delta);
    vec2 axis = delta/max(span,.0001);
    float along = dot(patch-a,axis);
    float side = length(patch-a-axis*along);
    if (distance(patch,a+axis*clamp(along,0.,span)) > tip_radius+.5) return 100000.;
    return clamp(along-sqrt(max(0.,tip_radius*tip_radius-side*side)),0.,span);
}
float surface_height(vec2 uv) {
    float h = texture(relief,uv).r;
    if (paint_tip && stroke_phase>=0.) h=mix(texture(prior_relief,uv).r,h,tip_weight(uv*map_size));
    return h*255.;
}
float soil_cover(vec4 levels, vec4 weights, vec2 local) {
    vec4 occupied = step(vec4(.005),levels);
    return edge_coverage(occupied,.5,local) * dot(levels,weights)/max(.001,dot(occupied,weights));
}
uniform sampler2D seasonal_flora : source_color, filter_nearest, repeat_disable;
uniform vec4 seasons;
uniform float cover;
uniform bool has_ice;
uniform sampler2D ice_field : filter_linear, repeat_disable;
uniform float wetness;
uniform float hot;
uniform float wind_force;
uniform float sun_angle;
void fragment() {
    vec2 cell = view_origin + UV * view_extent;
    vec2 p = floor(cell * 24.);
    float grain = noise(p * .18);
    float drift = noise(p * .052);
    vec2 dual = (p+.5)/24. + .5;
    vec2 local = fract(dual);
    vec4 terrain = corners_at(habitats,dual);
    vec4 water_corners = matching(terrain,1.);
    vec4 vein_corners = matching(terrain,3.);
    vec3 weights = vec3(surface_water(dual),
                        edge_coverage(matching(terrain,2.)+vein_corners,.5,local),
                        edge_coverage(matching(terrain,4.),.5,local));
    float vein = edge_coverage(vein_corners,.5,local);
    if (paint_tip && stroke_phase>=0.) {
        vec4 old = corners_at(pre_flood,dual);
        float tip = tip_weight(dual-.5);
        weights.g = mix(edge_coverage(matching(old,2.)+matching(old,3.),.5,local),weights.g,tip);
        weights.b = mix(edge_coverage(matching(old,4.),.5,local),weights.b,tip);
        vein = mix(edge_coverage(matching(old,3.),.5,local),vein,tip);
    }
    vec4 weights4 = vec4((1.-local.x)*(1.-local.y),local.x*(1.-local.y),
                         (1.-local.x)*local.y,local.x*local.y);
    float water = weights.r + (drift-.5)*.24 + (grain-.5)*.09;
    float rock = weights.g + (drift-.5)*.40;
    // A short travelling gust crosses the valley, with long quiet intervals.
    float gust_clock = mod(world_seconds + cell.x*.09 - cell.y*.045, 14.);
    float gust = smoothstep(.0,1.3,gust_clock) * (1.-smoothstep(2.4,4.0,gust_clock));
    gust += wind_force*(.45+.45*sin(world_seconds*2.+cell.y*.24));
    vec2 bend = vec2(floor(gust*(.6 + noise(p*.085)*1.6)),0.);
    vec3 grass = texture(meadow, (p+.5+bend)/256.).rgb;
    vec4 soil_corners = (corners_at(landscape,dual)-128.)/100.;
    vec2 soil = vec2(soil_cover(max(vec4(0.),soil_corners),weights4,local),
                     soil_cover(max(vec4(0.),-soil_corners),weights4,local));
    grass *= mix(vec3(1.), vec3(.68,.82,.67), smoothstep(.1,.9,soil.r+(grain-.5)*.12));
    vec3 yard = grain > .60 ? vec3(.72,.64,.44) : vec3(.66,.59,.40);
    grass = mix(grass, yard, smoothstep(.12,.8,soil.g+(drift-.5)*.30));
    // Patch density varies over several cells, with open space around settlements.
    vec2 plot = floor(p/16.);
    float colony = noise(plot*vec2(.23,.34) + noise(plot*.09)*1.6);
    float pick_flora = hash(plot+51.);
    float sprig_density = (.16+.63*smoothstep(.38,.67,colony+.11*soil.r))*(1.-smoothstep(.03,.52,soil.g));
    grass = mix(grass, vec3(.52,.57,.31)*(.91+.12*drift), (1.-smoothstep(.34,.57,colony))*.44*(1.-max(soil.r,soil.g)));
    if (water < .20 && rock < .25 && pick_flora < sprig_density) {
        vec2 jitter = floor(vec2(hash(plot+8.),hash(plot+31.))*3.);
        vec2 pixel = mod(p,16.) - jitter;
        pixel.x += floor(gust*clamp((12.-pixel.y)/9.,0.,1.)+.25);
        if (all(greaterThanEqual(pixel,vec2(0.))) && all(lessThan(pixel,vec2(16.)))) {
            float choice = hash(plot+63.);
            float family = choice < soil.r*.63 ? 1. : (choice > .80 && colony>.48 ? 2. : 0.);
            vec2 tile = vec2(floor(hash(plot+93.)*4.),family);
            vec4 sprig = texture(ground_flora,(tile*16.+pixel+.5)/vec2(64.,48.));
            grass = mix(grass,sprig.rgb,sprig.a);
        }
    }
    // A staggered patch carries one broad clump and an off-centre companion.
    // Different scales break up open ground while the settlement interior stays legible.
    if (water < .20 && rock < .25) {
        vec2 band = vec2(p.x + mod(floor(p.y/50.),2.)*32., p.y);
        vec2 block = floor(band/vec2(64.,50.));
        vec2 seed = vec2(hash(block+117.),hash(block+83.));
        vec2 foot = floor(vec2(24.,29.)+seed*vec2(16.,12.));
        vec2 q = mod(band,vec2(64.,50.))-foot;
        float edge = 1.-smoothstep(.34,.83,soil.g);
        float size = mix(1.40,2.30,seed.x);
        for (int j=0; j<2; j++) {
            vec2 offset = j==0 ? vec2(0.) : vec2(seed.y>.5 ? -15. : 15.,4.);
            float scale = j==0 ? size : size*.64;
            vec2 texel = floor((q-offset)/scale+vec2(8.,14.));
            if (all(greaterThanEqual(texel,vec2(0.))) && all(lessThan(texel,vec2(16.)))) {
                float variant = mod(floor(seed.y*4.)+float(j),4.);
                float row = soil.r>.38 ? 1. : (seed.x>.73 ? 2. : 0.);
                vec4 leaf = texture(ground_flora,(vec2(variant,row)*16.+texel+.5)/vec2(64.,48.));
                grass = mix(grass,leaf.rgb,leaf.a*edge*(.60+.28*seed.y-.24*soil.r));
            }
        }
        // Broken swathes of worn earth lead through the clearing.
        float lane = abs(fract((cell.y+.32*cell.x+1.25*noise(cell*.14))/4.)-.5)*4.;
        float rut = (1.-smoothstep(.12,.67,lane+.27*(drift-.5)))*smoothstep(.48,.88,soil.g);
        grass = mix(grass,vec3(.74,.66,.47),rut*(.17+.38*drift));
    }
    // Vegetation changes before roads, banks and relief are composited.
    float meadow_mask = (1.-clamp(soil.g,0.,1.))*(.65+.35*grain);
    float value = dot(grass,vec3(.27,.59,.14));
    vec3 spring = vec3(.19,.33,.15)+value*vec3(.67,.77,.36);
    vec3 summer = vec3(.06,.18,.12)+value*vec3(.49,.70,.43);
    vec3 autumn = vec3(.31,.22,.095)+value*vec3(.74,.60,.33);
    vec3 winter = vec3(.22,.235,.24)+value*vec3(.51,.50,.45);
    vec3 cover_color = spring*seasons.x+summer*seasons.y+autumn*seasons.z+winter*seasons.w;
    grass = mix(grass,cover_color,meadow_mask*dot(seasons,vec4(1.)));
    if (water < .22 && rock < .35 && pick_flora < sprig_density*.82) {
        vec2 glyph = mod(p,16.);
        float col = floor(hash(plot+73.)*4.);
        vec2 uv = (vec2(col*16.,0.)+glyph+.5)/64.;
        for(int i=0;i<4;i++){
            vec4 ink = texture(seasonal_flora,uv+vec2(0.,float(i)*.25));
            grass = mix(grass,ink.rgb,ink.a*seasons[i]);
        }
    }
    grass *= vec3(1.) + meadow_mask*(seasons.x*vec3(-.03,.08,-.04)
        + seasons.y*vec3(.02,.05,-.05) + seasons.z*vec3(.27,-.04,-.22)
        + seasons.w*vec3(.06,-.05,.13) + hot*vec3(.14,-.04,-.12));
    vec3 color = grass;
    if (rock > .36) {
        float strata = noise(p * vec2(.09,.18)) + (grain-.5)*.35;
        color = strata > .57 ? vec3(.52,.55,.46) : vec3(.43,.48,.42);
        if (strata < .39) color = vec3(.36,.42,.39);
        if (rock < .53 && grain < .65) color = grass * .91;
        color = mix(color,vec3(.32,.50,.47),vein*.65);
    }
    // Loose stones form scree pockets along exposed slopes, with occasional outliers.
    if (rock > .30 && water < .22) {
        vec2 block = floor(p/12.);
        float pocket = noise(block * vec2(.24,.38) + 8.);
        float stone_pick = hash(block+71.);
        if (stone_pick < .045 + .90*smoothstep(.48,.67,pocket)) {
            vec2 q = mod(p,12.) - vec2(5.+floor(hash(block+3.)*3.),6.);
            float size = 1.55 + stone_pick*2.8;
            float shape = abs(q.x+.37*q.y)*.80 + abs(q.y)*1.29;
            if (shape < size+.85) color = vec3(.30,.35,.31);
            if (shape < size) color = q.y < 0. ? vec3(.66,.67,.54) : vec3(.47,.50,.43);
        }
    }
    if (water > .36) {
        color = grain > .56 ? vec3(.64,.61,.42) : vec3(.53,.55,.36);
        if (water > .46) color = vec3(.39,.58,.46);
        if (water > .54) {
            // Keep the shoreline pinned; only surface highlights travel downstream.
            vec2 river_uv = (p+.5)/(24.*map_size);
            vec2 row = vec2(0.,1./map_size.y);
            vec2 channel = .5*texture(river_channels,river_uv).rg +
                .25*(texture(river_channels,river_uv-row).rg+texture(river_channels,river_uv+row).rg);
            float lateral = (p.x+.5)/24.-channel.x;
            float margin = smoothstep(.35,1.,abs(lateral)/max(.5,channel.y));
            vec2 flow = vec2(24.*lateral,p.y-6.*world_seconds);
            float ripples = noise(flow * vec2(.10,.61));
            color = vec3(.23,.46,.42);
            if (drift > .54) color += vec3(.025,.032,.023);
            if (ripples > .78) color += vec3(.07,.08,.06);
            float shallow = 1.-dot(water_corners,weights4);
            float crest = water_crest(flow,world_seconds);
            // A slower train of short wavelets appears in the bank shallows.
            vec2 bank_flow = vec2(lateral*24.,p.y-2.5*world_seconds);
            float wavelet = smoothstep(.76,.96,cos(bank_flow.y*.53+1.6*sin(bank_flow.x*.19))) *
                smoothstep(.42,.71,noise(bank_flow*vec2(.11,.075)));
            crest = mix(crest,wavelet,margin*.80);
            color += vec3(.21,.24,.18)*crest*(.76+.54*shallow);
        }
    }
    // Bank plants and stones share an anchor so clusters follow the shore at every zoom.
    vec2 patch = floor(p / 12.);
    float pick = hash(patch + 17.);
    vec2 foot = patch * 12. + vec2(4.+floor(pick*4.),8.);
    vec2 foot_dual = foot/24.+.5;
    float bank = surface_water(foot_dual);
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
    // Lotus pockets root in shallow water. The flow animation passes underneath.
    vec2 pad_plot = floor(p/16.);
    vec2 pad_anchor = (pad_plot*16.+8.)/24.+.5;
    float shallows = surface_water(pad_anchor);
    if (water > .54 && shallows > .55 && shallows < .94 && noise(pad_plot*.22) > .49 && hash(pad_plot+29.) < .48) {
        float variant = floor(hash(pad_plot+83.)*4.);
        vec4 pad = texture(shore_lotus,(vec2(variant*16.,0.)+mod(p,16.)+.5)/vec2(64.,16.));
        color = mix(color,pad.rgb,pad.a);
    }
    if (weights.b + (grain-.5)*.22 > .48) {
        color = grain > .64 ? vec3(.72,.63,.44) : vec3(.65,.56,.39);
    }
    if (has_ground_stress && water < .46 && rock < .48) {
        vec4 corners = corners_at(ground_stress,dual);
        vec4 prior = corners_at(prior_stress,dual);
        if (any(greaterThan(max(corners,prior),vec4(0.)))) {
            float dry_edge = mix(soil_cover(min(prior,vec4(4.))*.25,weights4,local),
                                 soil_cover(min(corners,vec4(4.))*.25,weights4,local),stress_phase);
            float ash_edge = mix(edge_coverage(prior,5.,local),edge_coverage(corners,5.,local),stress_phase);
            vec2 warp = floor(24. * vec2(noise(cell*.35),noise(cell*.31+17.)));
            vec2 tile_uv = (mod(p+warp,96.)+.5) / vec2(192.,96.);
            vec3 dry = texture(depleted,tile_uv).rgb;
            vec3 ash = texture(depleted,tile_uv+vec2(.5,0.)).rgb * mix(.85,1.11,noise(cell*.21));
            color = mix(color,mix(dry,ash,ash_edge),dry_edge);
        }
    }
    // Snow settles in coherent patches on horizontal surfaces; rock faces draw over it.
    float hollows = noise(p*.018)*.60 + drift*.28 + grain*.12;
    if (water < .49) {
        color *= 1.-wetness*(.08+.09*(1.-hollows));
        float snow = cover*smoothstep(hollows-.18,hollows+.12,cover);
        color = mix(color,vec3(.77,.83,.80)*(.86+.17*grain),snow*.91);
    } else if (water < .65) {
        color = mix(color,vec3(.69,.79,.80),cover*.31);
    }
    if (has_ice && water>.49) {
        float thickness = texture(ice_field,cell/map_size).r * 255./240.;
        float floe = smoothstep(.02,.19,thickness - .52*noise(p*.044));
        float fissure = 1.-smoothstep(.006,.028,abs(noise(p*.058)+.08*sin(p.y*.06)-.5));
        vec3 crust = mix(vec3(.61,.80,.83),vec3(.86,.92,.91),.5*grain+.4*cover);
        color = mix(color,crust-vec3(.16,.11,.08)*fissure,floe);
    }
    vec2 slope_normal = vec2(0.);
    if (has_relief && water < .46) {
        vec2 tile = floor(cell);
        vec2 uv = (tile+.5)/map_size;
        vec2 unit = 1./map_size;
        vec2 f = fract((p+.5)/24.);
        float h = surface_height(uv);
        float south = surface_height(uv+vec2(0.,unit.y));
        float north = surface_height(uv-vec2(0.,unit.y));
        float east = surface_height(uv+vec2(unit.x,0.));
        float west = surface_height(uv-vec2(unit.x,0.));
        slope_normal = .42*vec2(west-east,north-south);
        color *= 1.+.045*h;
        // One level is a walkable incline; two levels expose a stratified rock face.
        float south_face = h-south>1. ? (f.y-.48)*1.92 : -1.;
        float north_rim = h-north>1. ? (.08-f.y)*6. : -1.;
        float east_face = h-east>1. ? (f.x-.85)*4. : -1.;
        float west_face = h-west>1. ? (.10-f.x)*4. : -1.;
        float depth = max(max(south_face,north_rim),max(east_face,west_face))+.09*(drift-.5);
        if (depth > 0.) {
            float along = max(east_face,west_face)>max(south_face,north_rim) ? f.y : f.x;
            vec2 pixel = clamp(floor(vec2(along,depth)*32.),vec2(0.),vec2(31.));
            float variant = floor(hash(tile+14.)*2.);
            vec3 slab = texture(relief_art,(vec2(variant*32.,0.)+pixel+.5)/vec2(192.,32.)).rgb;
            color = slab*(east_face>south_face && east_face>west_face ? .86 : 1.);
        } else if (h==1.) {
            vec2 uphill = vec2(east-west,south-north);
            vec2 q = f-.5;
            vec2 oriented = abs(uphill.x)>abs(uphill.y) ? vec2(q.y,-q.x*sign(uphill.x)) : vec2(q.x,-q.y*(uphill.y<0. ? -1. : 1.));
            vec2 pixel = clamp(floor((oriented+.5)*32.),vec2(0.),vec2(31.));
            vec4 slope = texture(relief_art,(vec2((2.+floor(hash(tile)*2.))*32.,0.)+pixel+.5)/vec2(192.,32.));
            color = mix(color,slope.rgb,slope.a);
        }
        if (north-h>1.) color *= mix(.76,1.,smoothstep(0.,.26,f.y));
    }
    // Atlas normals are in map coordinates. Quantise diffuse light on solid ground only.
    vec3 normal = texture(micro_relief,(p+.5)/256.).rgb*2.-1.;
    normal.xy += slope_normal;
    float diffuse = dot(normalize(normal),normalize(vec3(-.52+sun_angle*.48,-.66,.69)));
    float band = floor(clamp(diffuse,0.,1.)*5.)*.20;
    float amplitude = mix(.22,.34,clamp(rock,0.,1.))*(1.-smoothstep(.30,.50,water));
    color *= 1.+texture_depth*amplitude*(band-.58);
    // Material displaced by the stroke crests locally, then settles into the actual biome.
    if (paint_tip && stroke_phase>=0. && stroke_phase<1.) {
        vec4 prior = corners_at(pre_flood,dual);
        float changed = dot(step(vec4(.5),abs(prior-terrain)),weights4);
        if (changed>.02) {
            vec2 patch = floor(cell)+.5;
            float leg = distance(tip_a,tip_b);
            float total = max(.001,leg+distance(tip_b,tip_c));
            float arrival = min(brush_contact(patch,tip_a,tip_b),
                                leg+brush_contact(patch,tip_b,tip_c))/total;
            float local_start = clamp((arrival-tip_range.x)/max(.001,tip_range.y-tip_range.x),0.,1.);
            float u = clamp((stroke_phase-.65*local_start)/.35,0.,1.);
            vec2 offset = fract((p+.5)/24.)-.5;
            offset += .16*(vec2(hash(patch),hash(patch+17.))-.5);
            float radius = length(offset*vec2(1.,1.35));
            float swell = smoothstep(.04,.46,u)*(1.-smoothstep(.46,1.,u));
            float mound = 1.-smoothstep(.49*swell,.49*swell+.055,radius);
            float wave = 1.-smoothstep(.012,.065,abs(radius-(.06+.66*u)));
            float shore_change = dot(abs(matching(prior,1.)-water_corners),weights4);
            vec3 sediment = mix(vec3(.48,.37,.25),vec3(.82,.72,.49),grain);
            color = mix(color,sediment,mound*swell*changed*.82);
            color = mix(color,mix(sediment,vec3(.86,.94,.86),shore_change),
                        wave*changed*sin(3.14159*u)*(.32+.52*shore_change));
        }
    }
    // Cloud shadows travel through world space with the replay clock.
    float cloud = smoothstep(.43, .72, noise(cell * .073 + vec2(world_seconds * .035, 0.)));
    color *= mix(vec3(1.025,1.015,1.), vec3(.90,.94,.97), cloud);
    COLOR = vec4(color, 1.);
}
