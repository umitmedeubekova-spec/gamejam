// Atlas cells are 64 pixels tall. Move the torso as a unit and resize the
// folded legs between the hip and sole of the seated drawing.
uniform float seat_hip_row = 46.0;
uniform float seat_sole_row = 58.0;
uniform float seat_hip_shift = 0.0;
uniform float seat_sole_shift = 0.0;

vec2 seat_uv(vec2 uv, float atlas_height) {
	if (abs(seat_hip_shift) + abs(seat_sole_shift) < 0.001) {
		return uv;
	}
	float pixel_y = uv.y * atlas_height;
	float row = mod(pixel_y, 64.0);
	float hip = seat_hip_row - seat_hip_shift;
	float sole = seat_sole_row - seat_sole_shift;
	float mapped = row + seat_hip_shift;
	if (row >= sole) {
		mapped = row + seat_sole_shift;
	} else if (row > hip) {
		mapped = mix(seat_hip_row, seat_sole_row, (row - hip) / max(sole - hip, 1.0));
	}
	return vec2(uv.x, (pixel_y - row + clamp(mapped, 0.1, 63.9)) / atlas_height);
}
