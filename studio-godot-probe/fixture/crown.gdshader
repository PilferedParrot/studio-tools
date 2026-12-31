shader_type spatial;
render_mode unshaded;
uniform float brightness = 1.0;
void fragment() { ALBEDO = vec3(0.11, 0.84, 0.35) * brightness; }
