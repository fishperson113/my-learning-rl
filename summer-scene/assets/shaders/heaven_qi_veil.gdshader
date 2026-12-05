shader_type canvas_item;
render_mode unshaded;
uniform float cast_seconds;
uniform sampler2D flow_sheet : filter_nearest, repeat_disable;
varying vec4 stream_data;
void vertex() {
    stream_data = COLOR;
}
float hash(vec2 p) {
    vec3 q = fract(vec3(p.xyx) * vec3(.1031,.1030,.0973));
    q += dot(q,q.yzx+33.33);
    return fract((q.x+q.y)*q.z);
}
float noise(vec2 p) {
    vec2 i=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(hash(i),hash(i+vec2(1.,0.)),f.x),
               mix(hash(i+vec2(0.,1.)),hash(i+1.),f.x),f.y);
}
void fragment() {
    float seed=stream_data.r*29.;
    float t=cast_seconds;
    vec2 p=(floor(UV*vec2(104.,54.))+.5)/vec2(104.,54.)*2.-1.;
    vec2 v=vec2(p.x*2.0-t*.47+seed,p.y*2.65+seed*.48);
    float billow=noise(v+vec2(0.,t*.13));
    float curl=noise(v*2.3+billow*1.6);
    float fold=p.y+.18*sin(p.x*4.3+seed+t*.64)+.25*(billow-.5);
    // The trailing edge narrows behind the advancing front.
    float width=mix(.46,1.10,smoothstep(-.90,.34,p.x));
    float r=length(vec2(p.x*1.04,fold*1.26/width));
    float body=1.-smoothstep(.37,.92,r+.32*(curl-.5));
    float layers=.52*billow+.32*curl+.16*noise(v*4.7+curl);
    float strands=.5+.5*sin(fold*14.+4.*billow+seed-t*.9);
    float density=body*smoothstep(.16,.74,layers+.12*strands);
    float crest=smoothstep(.48,.8,layers+.16*strands);
    float lip=body*smoothstep(.02,.62,p.x)*(1.-smoothstep(.05,.34,abs(fold-.12*sin(v.x*2.))));
    vec3 color=mix(vec3(.30,.65,.59),vec3(.92,.98,.79),max(crest,lip));
    density=max(density,lip*.78);
    float frame = mod(floor(t * 12.0 + seed), 12.0);
    vec2 pixel = clamp(floor(vec2(fract(UV.x * 2.0), UV.y) * 64.0), vec2(0.), vec2(63.)) + .5;
    float ribbon = texture(flow_sheet, (vec2(frame, 2.) * 64.0 + pixel) / vec2(768.,256.)).a;
    COLOR=vec4(color,max(density,body*ribbon*.70)*stream_data.a);
}
