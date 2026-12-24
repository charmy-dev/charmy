"""Resize the window vertically to compare linear layout weights."""

import charmy as cm


def add_button(window: cm.Window, text: str, weight: int) -> None:
	cm.Button(
		window,
		text=text,
		on_click=lambda: print(f"Clicked: {text}"),
		profiles={
			"default": cm.button.ButtonProfile(
				size=(240, 36),
				min_size=(240, 26),
				max_size=(240, 84),
				shape=cm.styles.shape.RoundRect(
					(0, 0), cm.profile_ref("widget.size"), 5
				),
				background=cm.styles.texture.LinearGradient(
					(0, 0), (0, cm.profile_ref("widget.height")), {
						0: (180, 180, 180),
						0.3: (240, 240, 240),
						1: (180, 180, 180),
					},
				),
				border_width=1,
				border_texture=(200, 200, 200),
			),
			"hover": cm.button.ButtonProfile(
				background=cm.styles.texture.LinearGradient(
					(0, 0), (0, cm.profile_ref("widget.height")), {
						0: (140, 140, 140),
						0.3: (210, 210, 210),
						1: (140, 140, 140),
					},
				),
			),
		},
	).put(stretch_share_ratio=weight)


def main() -> None:
	window = cm.Window(size=(240, 132), title="Linear layout")
	add_button(window, "Fixed (0)", 0)
	add_button(window, "Weight 1", 1)
	add_button(window, "Weight 2", 2)
	cm.mainloop()


if __name__ == "__main__":
	main()
