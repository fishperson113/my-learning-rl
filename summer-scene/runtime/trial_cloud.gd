extends RefCounted

# Both natural and Heaven-summoned clouds use the same atlas, wind and silhouette.
static func paint(canvas: CanvasItem, sheet: Texture2D, anchor: Vector2, bounds: Rect2,
		cell: float, id: int, form: int, seconds: float, breadth: float,
		opacity: float, disperse := 0.0, hud := Rect2()) -> void:
	var phase := floori(seconds*(4.+form*.6)+id*3)%8
	var width := cell*breadth
	var center := anchor + Vector2(sin(seconds*1.8+id)*.09,-2.35-form*.12)*cell
	var origin := (center-Vector2(.5,.47*.65)*width).round()
	for half in 2:
		var shift := Vector2((half*2-1)*.65,-.17)*cell*disperse
		var box := Rect2(origin+Vector2(half*width*.5,0)+shift,Vector2(width*.5,width*.65))
		var clipped := box.intersection(bounds)
		if clipped.has_area() and not clipped.intersects(hud):
			var ratio := Vector2(48,64)/box.size
			var sample := Rect2(Vector2(phase*96+half*48,form*64)+(clipped.position-box.position)*ratio,clipped.size*ratio)
			canvas.draw_texture_rect_region(sheet,clipped,sample,Color(1,1,1,opacity*(1.-disperse)))
