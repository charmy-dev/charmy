"""Charmy lines and shapes APIs.

This module implements Charmy's ability to express and draw lines and shapes.

Lines
-----
Lines are divided into following types: lines for straight lines, polylines, circle arcs, ellipse
arcs (not implemented), quadratic Bezier curves and cubic Bezier curves.

Each `LinePath` object can either be used to express a path, to be used to express a part of a 
shape, or to be drawn on a window directly. Paths expressed by lines may be used in animations in 
the future; shapes expressed by a list of lines can be drawn (see Shape section below); lines that 
are drawn directly are called `DrawnLine`, which can have their texture and line width be specified 
and adjusted.

Shapes
------
In Charmy, all shapes can be expressed by a sequence of lines. Shapes are divided into following
types: Any Shape, Rect, RoundedRect. Backends that does not support drawing `any_shape` 
(line-sequence-expressed shapes) will be able to draw some of the other shape types directly using 
its renderer's 
API.

Each `Shape` object can either be used to express a shape of a widget or be drawn on a window. 
Shapes that are drawn on windows are called `DrawnShape`, which can have their inside texture, 
border width, and border texture be specified and adjusted.
"""

from __future__ import annotations as _

import typing as _typing

import warnings as _warnings
from dataclasses import dataclass as _dataclass
from abc import abstractmethod as _abstractmethod
import json as _json
import reactive_caching as _reactive_caching

from ..utils import \
    geo_math as _geo_math, \
    var as _var, \
    type_checking as _type_checking, \
    marks as _marks


# region Lines

class LinePath(_reactive_caching.CachedClass):
    """Base class of all line paths."""

    type: _typing.ClassVar[str] = "line_path_class"

    def __init__(self):
        super().__init__()

    @property
    def start_point(self) -> Point:
        raise NotImplementedError

    @property
    def end_point(self) -> Point:
        raise NotImplementedError

    def fallback(self, _from: list[type[LinePath]] = []) -> list[LinePath]:
        """Fallback ability of the line. For final fallback, warn that the line cannot be drawn.

        :param _from: Fallback path, for internal use
        :return value: Alternative sequence of lines that represents or simulate the same line
        """
        _warnings.warn(f"Line type {self.type} could not be drawn in any alternative method.")
        return []

    @property
    def boundary(self) -> RectRange:
        """Rectangle boundary of the line."""
        _warnings.warn(f"Line type {self.type} does not support getting boundary.")
        return (0, 0), (0, 0)

    @staticmethod
    def find_class_by_type(type_name: str) -> type[LinePath] | None:
        """Find a line class by line type, return `None` if not found.

        :param type_name: Line type in string
        """
        for cls in LinePath.__subclasses__():
            if cls.type == type_name:
                return cls
        else:
            return None

    @staticmethod
    def from_json(json_content: dict[str, _typing.Any] | str) -> LinePath:
        """Create a shape object from json content.

        This function is a static method of LinePath and its subclasses. It creates and returns a 
        line object base on the JSON content given. This will be useful when loading line config 
        from styles.

        :param json_content: The JSON content, either Python dict or raw string data

        JSON Format
        -----------
        Lines can be represented in JSON in a structured way. Each JSON data must has a `type` key 
        that defines the type of the line, and also other keys and values that specify the params 
        for that line. The following is an example for polylines.

        .. code-block:: python

            {
            "type": "polyline", 
            "points": [
                (10, 10), (100, 50), (50, 100)
            ],
            }
        """
        # Convert raw content to JSON
        if isinstance(json_content, str):
            json_content = _json.loads(json_content)
            assert type(json_content) is dict
            # 👆 Must assert the type here, because the fucking json module did not specify the 
            # type of the return value of loads()
        if not isinstance(json_content["type"], str):
            raise TypeError("Invalid line JSON.")
        line_type = json_content["type"]
        cls = LinePath.find_class_by_type(line_type)
        if cls is None:
            raise CharmyShapeError(f"Invalid line type {line_type}.")
        params = json_content.copy()
        params.pop("type")
        return cls(**params)


@_dataclass
class Line(LinePath):
    """Represents lines.

    :param points: List of the 2 points that determines the line
    """
    type: _typing.ClassVar[str] = "line"
    points: _var.VarOrVal[list[Point]]

    def __post_init__(self):
        """Init parent class and validate number of points"""
        # super() init
        super().__init__()
        # Var conversion
        points = _var.unpack_var(self.points, [])
        # Points check
        if len(points) != 2:
            raise ValueError("A line must be defined with and only with 2 points."\
                + " Did you mean PolyLine for more than 2 points?" if len(points) > 2 else ""
                )

    def fallback(self, _from: list[type[LinePath]] = []) -> list[LinePath]:
        """Convert line to single polyline.

        :param _from: Fallback path, for internal use
        :return value: Alternative sequence of lines that represents or simulate the same line
        """
        # If backend not supports line but supports polyline
        # Fall back to polyline if backend not supported
        if PolyLine not in _from:
            return [PolyLine(self.points)]
        else:
            return LinePath.fallback(self, [*_from, self.__class__])

    def to_polyline(self) -> PolyLine:
        """Convert line to polyline."""
        return PolyLine(self.points)

    @property
    def start_point(self) -> Point:
        """Starting point of the line."""
        # Var conversion
        points = _var.unpack_var(self.points, [])
        # return the fuck
        return points[0]

    @property
    def end_point(self) -> Point:
        """Ending point of the line"""
        points = _var.unpack_var(self.points, [])
        return points[-1]

    @_reactive_caching.cached_property(["points"])
    def boundary(self) -> RectRange:
        """Rectangle boundary of single-section line."""
        # Var conversion
        points = _var.unpack_var(self.points, [])
        # Yes again, return the fuck
        return (
            (min(points[0][0], points[1][0]), min(points[0][1], points[1][1])), 
            (abs(points[1][0] - points[0][0]), abs(points[1][1] - points[0][1]))
            )

@_dataclass
class PolyLine(LinePath):
    """Represents polylines.

    :param points: List of points that determines the line(s)
    """
    type: _typing.ClassVar[str] = "polyline"
    points: _var.VarOrVal[list[Point]]

    def __post_init__(self):
        """Init parent class and validate number of points"""
        # super() init
        super().__init__()
        # Var conversion
        points = _var.unpack_var(self.points, [])
        # Points check
        if len(points) <= 1:
            raise ValueError("At least 2 points are required to form a (poly)line.")
        # elif len(self.points) == 2:
        #     warnings.warn(
        #         "Consider using Line for exactly 2 points (although using PolyLine still works).",
        #         stacklevel=2
        #     )

    def fallback(self, _from: list[type[LinePath]] = []) -> _typing.Sequence[LinePath]:
        """Convert polyline to list of lines.

        :param _from: Fallback path, for internal use
        :return value: Alternative sequence of lines that represents or simulate the same line
        """
        # If backend not supports polyline but supports line
        # Fall back to multiple lines if backend not supported
        if Line not in _from:
            return self.to_lines()
        else:
            return LinePath.fallback(self, [*_from, self.__class__])

    def to_lines(self) -> list[Line]:
        """Convert self to lines segments."""
        # Var conversion
        points = _var.unpack_var(self.points, [])
        # Routine
        lines: list[Line] = []
        for point_index in range(len(points)):
            if point_index == 0:
                continue
            lines.append(Line([points[point_index - 1], points[point_index]]))
        return lines

    @staticmethod
    def join(lines: list[PolyLine | Line]) -> PolyLine:
        """Join multiple lines / polylines to one single polyline."""
        if len(lines) == 0:
            raise ValueError("Cannot join nothing into a polyline!")
        result_points = [lines[0].start_point]
        for line in lines:
            line_points = _var.unpack_var(line.points, [])
            for index, point in enumerate(line_points):
                if index == 0:
                    continue
                result_points.append(point)
        return PolyLine(result_points)

    @property
    def start_point(self) -> Point:
        """Start point of this polyline."""
        points = _var.unpack_var(self.points, [])
        return points[0]

    @property
    def end_point(self) -> Point:
        """End point of this polyline"""
        points = _var.unpack_var(self.points, [])
        return points[-1]

    @_reactive_caching.cached_property(["points"])
    def boundary(self) -> RectRange:
        """Rectangle boundary of polyline."""
        points = _var.unpack_var(self.points, [])
        points_x: list[int] = [point[0] for point in points]
        points_y: list[int] = [point[1] for point in points]
        min_x, max_x = min(points_x), max(points_x)
        min_y, max_y = min(points_y), max(points_y)
        width = max_x - min_x
        height = max_y - min_y
        return (min_x, min_y), (width, height)

class Curve(LinePath):
    """Class representing curves, should not be used in rendering.

    Tips
    ----
    For self-defined curves, consider using sequence of quadratic Beziers.
    """

    def __init__(self) -> None:
        super().__init__()

    def draw(self):
        raise TypeError("Curve class is only used for classification, and cannot be drawn!")

    @_abstractmethod
    def flatten(self, tolerance: int = 15) -> PolyLine: ...

@_dataclass
class CircleArc(Curve):
    """Represents circle arcs.

    Coordinate System
    -----------------
    - 0° is at the top (positive Y direction)
    - Angles increase clockwise

    :param center: Coordinates of the center of the circle
    :param radius: Radius of the circle, in integer
    :param start_orient: Starting orientation in integer degrees
    :param end_orient: Ending orientation in integer degrees
    """
    type: _typing.ClassVar[str] = "circle_arc"
    center: _var.VarOrVal[Point]
    radius: _var.VarOrVal[int]
    start_orient: _var.VarOrVal[int]
    end_orient: _var.VarOrVal[int]

    def __post_init__(self):
        """Init parent class."""
        super().__init__()

    @property
    def start_point(self) -> Point:
        # Vars conversion
        center = _var.unpack_var(self.center, (0, 0))
        radius = _var.unpack_var(self.radius, 0)
        start_orient = _var.unpack_var(self.start_orient, 0)
        # yes yes return the fuck
        return _geo_math.point_on_circle(center, radius, start_orient)

    @property
    def end_point(self) -> Point:
        # vars conversion
        center = _var.unpack_var(self.center, (0, 0))
        radius = _var.unpack_var(self.radius, 0)
        end_orient = _var.unpack_var(self.end_orient, 0)
        # do i have to write this everywhere?
        return _geo_math.point_on_circle(center, radius, end_orient)

    def fallback(self, _from: list[type[LinePath]] = []) -> list[LinePath]:
        """
        Simulates the circle arc using a sequence of Cubic Bezier curves.
        """
        # Vars conversion
        center = _var.unpack_var(self.center, (0, 0))
        radius = _var.unpack_var(self.radius, 0)
        start_orient = _var.unpack_var(self.start_orient, 0)
        end_orient = _var.unpack_var(self.end_orient, 0)
        # Convert to cubic Bezier
        if CubicBezier in _from:
            # If nowhere to fallback, raise warning
            return LinePath.fallback(self, [*_from, self.__class__])
        beziers = _geo_math.arc_to_cubic_beziers(
            center, radius, start_orient, end_orient)
        # and return the ______
        return [CubicBezier(b) for b in beziers]

    def flatten(self, tolerance: float = 15.0) -> PolyLine:
        """Flatten the circle arc into a PolyLine approximation."""
        # Vars conversion
        center = _var.unpack_var(self.center, (0, 0))
        radius = _var.unpack_var(self.radius, 0)
        start_orient = _var.unpack_var(self.start_orient, 0)
        end_orient = _var.unpack_var(self.end_orient, 0)
        # Calc and return flattened curve, which is also a fuck
        points = _geo_math.flatten_circle_arc(
            center, radius, start_orient, end_orient,
            tolerance=tolerance)
        return PolyLine(points)

    @_reactive_caching.cached_property(["center", "radius", "start_orient", "end_orient"])
    def boundary(self) -> RectRange:
        """Rect range of the circle arc.

        Calculation code written by Gemini, model: 3 Flash
        """
        # Vars conversion
        center = _var.unpack_var(self.center, (0, 0))
        radius = _var.unpack_var(self.radius, 0)
        start_orient = _var.unpack_var(self.start_orient, 0)
        end_orient = _var.unpack_var(self.end_orient, 0)
        # Calc boundary
        considered_points: list[tuple[int, int]] = [self.start_point, self.end_point]
        extremes = [
            (0,   (center[0],          center[1] - radius)),
            (90,  (center[0] + radius, center[1])),
            (180, (center[0],          center[1] + radius)),
            (270, (center[0] - radius, center[1]))
        ]
        for angle, pt in extremes:
            if _geo_math.is_angle_covered(angle, start_orient, end_orient):
                considered_points.append(pt)
        points_x = [p[0] for p in considered_points]
        points_y = [p[1] for p in considered_points]
        min_x, max_x = min(points_x), max(points_x)
        min_y, max_y = min(points_y), max(points_y)
        return (min_x, min_y), (max_x - min_x, max_y - min_y)

@_dataclass
class EllipseArc(Curve):
    """Represents arcs trimmed from ellipses.

    Note that this is NOT IMPLEMENTED and NOT PLANNED currently. 
    You may see this as avandoned codes.

    :param center: Coordinates of the center of the oval
    :param v_radius: Vertical radius in integer
    :param h_radius: Horizontal radius in integer
    :param rotation: Rotation in integer degrees
    :param start_orient: Starting orientation in integer degrees
    :param end_orient: Ending orientation in integer degrees
    """
    type: _typing.ClassVar[str] = "ellipse_arc"
    center: _var.VarOrVal[Point]
    v_radius: _var.VarOrVal[int]
    h_radius: _var.VarOrVal[int]
    rotation: _var.VarOrVal[int]
    start_orient: _var.VarOrVal[int]
    end_orient: _var.VarOrVal[int]

    def __post_init__(self):
        raise NotImplementedError("Ellipse arc is not fully implemented yet.")
        super().__init__()
        if not -360 < self.rotation < 360:
            self.rotation = self.rotation % 360

@_dataclass
class QuadraticBezier(Curve):
    """Represents quadratic Bezier curves.

    :param points: List of the 3 points that determines the curve.
    """
    type: _typing.ClassVar[str] = "quadratic_bezier"
    points: _var.VarOrVal[list[Point]]

    def __post_init__(self):
        """Init parent class and validate number of points"""
        super().__init__()
        points = _var.unpack_var(self.points, [])
        if len(points) != 3:
            raise ValueError("Quadratic Bezier curves must be defined with and only with 3 points!")

    @property
    def start_point(self) -> Point:
        points = _var.unpack_var(self.points, [])
        return points[0]

    @property
    def end_point(self) -> Point:
        points = _var.unpack_var(self.points, [])
        return points[-1]
    
    def fallback(self, _from: list[type[LinePath]] = []) -> list[LinePath]:
        """Convert quadratic Bezier curves to cubic.

        :param _from: Fallback path, for internal use
        :return value: Alternative sequence of lines that represents or simulate the same line
        """
        points = _var.unpack_var(self.points, [])
        if CubicBezier not in _from:
            # Use cubic Beziers to express, vibed with ChatGPT
            p0, p1, p2 = points
            k = 2/3
            return [CubicBezier([
                p0,
                (int(round(p0[0] + k*(p1[0] - p0[0]), 0)), 
                    int(round(p0[1] + k*(p1[1] - p0[1]), 0))),
                (int(round(p2[0] + k*(p1[0] - p2[0]), 0)), 
                    int(round(p2[1] + k*(p1[1] - p2[1]), 0))),
                p2
            ])]
        else:
            return LinePath.fallback(self, [*_from, self.__class__])

    def flatten(self, tolerance: float = 15.0) -> PolyLine:
        """Flatten the quadratic Bezier curve into a PolyLine approximation."""
        points = _var.unpack_var(self.points, [])
        polyline_points = _geo_math.flatten_quadratic_bezier(points, tolerance)
        return PolyLine(polyline_points)

    @_reactive_caching.cached_property(["points"])
    def boundary(self) -> RectRange:
        """Rectangle boundary of quadratic Bezier.

        This function was vibed with GitHub Copilot, model GPT-5 mini. 
        **No white box tests carried out so far.**

        Compute extrema by solving derivative = 0 for x and y separately, include
        t in (0,1) and endpoints.
        """
        points = _var.unpack_var(self.points, [])
        p0, p1, p2 = points

        candidate_points: list[tuple[int, int]] = [p0, p2]
        ts = _geo_math.quadratic_bezier_internal_t_roots((p0, p1, p2))
        for t in ts:
            x_f, y_f = _geo_math.evaluate_quadratic_bezier((p0, p1, p2), t)
            candidate_points.append((int(round(x_f)), int(round(y_f))))

        xs = [pt[0] for pt in candidate_points]
        ys = [pt[1] for pt in candidate_points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return (min_x, min_y), (max_x - min_x, max_y - min_y)

@_dataclass
class CubicBezier(Curve):
    """Represents cubic Bezier curves.

    The Points
    ----------
    Almost ame as SVG path, you should give the points in order of:
        1. Starting point
        2. 1st control point
        3. 2nd control point
        4. Ending point

    :param points: List of the 3 points that determines the curve
    """
    type: _typing.ClassVar[str] = "cubic_bezier"
    points: _var.VarOrVal[list[Point]]

    def __post_init__(self):
        """Init parent class and validate number of points"""
        super().__init__()
        points = _var.unpack_var(self.points, [])
        if len(points) != 4:
            raise ValueError("Cubic Bezier curves must be defined with and only with 4 points!")

    @property
    def start_point(self) -> Point:
        points = _var.unpack_var(self.points, [])
        return points[0]

    @property
    def end_point(self) -> Point:
        points = _var.unpack_var(self.points, [])
        return points[-1]

    def flatten(self, tolerance: float = 15.0) -> PolyLine:
        """Flatten the cubic Bezier curve into a PolyLine approximation."""
        points = _var.unpack_var(self.points, [])
        points = _geo_math.flatten_cubic_bezier(points, tolerance)
        return PolyLine(points)

    @_reactive_caching.cached_property(["points"])
    def boundary(self) -> RectRange:
        """Rectangle boundary of cubic Bezier using helpers in geo_math.
        
        This function was vibed by GitHub Copilot, model GPT-5 mini. 
        **No white box tests carried out so far.**
        """
        points = _var.unpack_var(self.points, [])

        p0, p1, p2, p3 = points

        candidate_points: list[tuple[int, int]] = [p0, p3]
        ts = _geo_math.cubic_bezier_derivative_roots((p0, p1, p2, p3))
        for t in ts:
            x_f, y_f = _geo_math.evaluate_cubic_bezier((p0, p1, p2, p3), t)
            candidate_points.append((int(round(x_f)), int(round(y_f))))

        xs = [pt[0] for pt in candidate_points]
        ys = [pt[1] for pt in candidate_points]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return (min_x, min_y), (max_x - min_x, max_y - min_y)


# region Shapes

class CharmyShapeError(Exception): ...

class ShapeType(_reactive_caching.CachedClass):
    """Base class of shapes."""
    type: _typing.ClassVar[str] = "shape_type"

    def __init__(self, *args, **kwargs):
        super().__init__()

    @property
    @_abstractmethod
    def boundary(self) -> RectRange: ...

    @_abstractmethod
    def __contains__(self, point: Point) -> bool: ...

    @staticmethod
    def find_class_by_type(type_name: str) -> type[ShapeType] | None:
        """Find a shape class by shape type, return `None` if not found.

        :param type_name: Shape type in string
        """
        for cls in SingleShape.__subclasses__():
            if cls.type == type_name:
                return cls
        else:
            return None

    @staticmethod
    def from_json(json_content: ShapeJSON | str) -> ShapeType:
        """Create a shape object from json content.

        This function is a static method of AnyShape and its subclasses. It creates and returns a 
        shape object base on the JSON content given. This will be useful when loading shape config 
        from styles.

        :param json_content: The JSON content, either Python dict or raw string data

        JSON Format
        -----------
        Shapes can be represented in JSON in a structured way. Each JSON data must has a `type` key 
        that defines the type of the shape, and also other keys and values that specify the params 
        for that shape. The following is an example for rectangles.

        .. code-block:: python

            {
            "type": "rect", 
            "pos": (50, 50), 
            "size": (100, 100), 
            }
        """
        # Convert raw content to JSON
        if isinstance(json_content, str):
            json_content = _json.loads(json_content)
            json_content = _typing.cast(dict, json_content)
            # 👆 Must cast the type here, because the fucking json module did not specify the 
            # type of the return value of loads()
        if not isinstance(json_content["type"], str):
            raise TypeError("Invalid shape JSON.")
        shape_type = json_content["type"]
        cls = ShapeType.find_class_by_type(shape_type)
        if cls is None:
            raise CharmyShapeError(f"Invalid shape type {shape_type}.")
        params = json_content.copy()
        params.pop("type")
        return cls(**params)

    @staticmethod
    def from_profile_value(
            profile_value: _type_checking.ProfileProp[ShapeJSON | ShapeType]
            ) -> ShapeType:
        """Load shape from profile value.

        If is JSON, load from JSON, otherwise return as-is.
        """
        if profile_value == _marks.profile_value_fallback_mark:
            raise TypeError("Profile value used to build shape must be actual value.")
        elif isinstance(profile_value, dict):
            return ShapeType.from_json(profile_value)
        elif isinstance(profile_value, SingleShape):
            return profile_value
        else:
            raise TypeError(
                f"Profile value given to build shape is in wrong type {type(profile_value)}, "
                "while expected ProfileProp[ShapeJSON | SingleShape]."
                )

class SingleShape(ShapeType):
    """Base class of all single shapes."""
    type: _typing.ClassVar[str] = "single_shape"

    def __init__(self):
        super().__init__()

    @property
    @_abstractmethod
    def lines(self) -> list[LinePath]: ...

    @_reactive_caching.cached_property(["lines"])
    def boundary(self) -> RectRange:
        """Rect range of a shape."""
        if len(self.lines) == 0:
            return (0, 0), (0, 0)
        line_boundaries = [line.boundary for line in self.lines]
        xs = [
            *[pos[0] for pos, _ in line_boundaries], 
            *[pos[0] + size[0] for pos, size in line_boundaries], 
            ]
        ys = [
            *[pos[1] for pos, _ in line_boundaries], 
            *[pos[1] + size[1] for pos, size in line_boundaries], 
            ]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return (min_x, min_y), (max_x - min_x, max_y - min_y)

    def _validate_lines(self):
        """Validate if lines form a valid closed shape."""
        if len(self.lines) == 0:
            return True
        last_line_end: Point = self.lines[-1].end_point
        # 👆 Set last_line_end to end point of the last line, a valid shape must be closed.
        for line in self.lines:
            if line.start_point != last_line_end:
                return False
            last_line_end = line.end_point
            # 👆 Set last_line_end to end point of current line, lines must be connected.
        return True

    def flatten(self, tolerance: int = 15) -> PolyLine:
        """Convert all curve edges to polyline and merge the shape into a single polyline."""
        lines: list[Line | PolyLine] = []
        for line in self.lines:
            if isinstance(line, Curve):
                lines.append(line.flatten(tolerance))
            else:
                lines.append(line) # type: ignore
        return PolyLine.join(lines)

    def __contains__(self, point: Point) -> bool:
        """Perform a hit test and test if a point is within shape."""
        if not (
            self.boundary[0][0] < point[0] < self.boundary[0][0] + self.boundary[1][0] and \
            self.boundary[0][1] < point[1] < self.boundary[0][1] + self.boundary[1][1]
            ):
            # If not even in shape's bound box, skip the winding test
            return False
        point_x, point_y = point
        winding: int = 0
        shape_lines = self.flatten(30).to_lines()
        for line in shape_lines:
            if not line.boundary[0][1] <= point[1] <= line.boundary[0][1] + line.boundary[1][1] or \
                line.boundary[0][1] + line.boundary[1][1] < point[1]:
                # If the line's bbox doesn't even lies on the ray from target point
                continue # impossible to intersect with this line, so skip
            ## Winding test, vibed with ChatGPT Web (model GPT-5.3 Mini)
            start_x, start_y = line.start_point
            end_x, end_y = line.end_point
            # explicit horizontal edge skip (robustness)
            if start_y == end_y:
                continue
            if not (min(start_y, end_y) <= point_y < max(start_y, end_y)):
                continue
            cross = (
                (end_x - start_x) * (point_y - start_y)
                - (point_x - start_x) * (end_y - start_y)
            )
            if cross > 0:
                winding += 1
            elif cross < 0:
                winding -= 1
        return winding != 0

class AnyShape(SingleShape):
    """Shapes made up with sequence of lines."""

    def __init__(self, lines: _typing.Sequence[LinePath | LineJSON]):
        """To initialize and validate a shape.

        :param lines: The lines that form the shape
        """

        super().__init__()

        self._lines: _var.VarOrVal[_typing.List[LinePath]] = [
            # Append as-is or load from json
            line if isinstance(line, LinePath) else LinePath.from_json(line) \
                for line in lines
            ]
        if not self._validate_lines():
            _warnings.warn("Specified lines do not form a valid closed shape.")

    @property
    def lines(self) -> list[LinePath]:
        """Lines that forms the AnyShape, converted into value if was set to var."""
        return _var.unpack_var(self._lines, [])

@_dataclass
class Rect(SingleShape):
    """Represents rectangles in Charmy.

    :param position: The position of the rectangle
    :param size: The size of the rectangle
    """
    type: _typing.ClassVar[str] = "rect"

    pos: _var.VarOrVal[Point]
    size: _var.VarOrVal[Size]

    def __post_init__(self):
        """Init parent class."""
        super().__init__()

    @_reactive_caching.cached_property(["pos", "size"])
    def lines(self) -> list[LinePath]:
        """Lines of the rect."""
        pos = _var.unpack_var(self.pos, (0, 0))
        size = _var.unpack_var(self.size, (0, 0))
        polyline = PolyLine([
            (pos[0],            pos[1]), 
            (pos[0] + size[0],  pos[1]), 
            (pos[0] + size[0],  pos[1] + size[1]), 
            (pos[0],            pos[1] + size[1]), 
            (pos[0],            pos[1]), 
            ])
        return [polyline]

    @_reactive_caching.cached_property(["pos", "size"])
    def boundary(self) -> RectRange:
        """Bounding box of the rect."""
        pos = _var.unpack_var(self.pos, (0, 0))
        size = _var.unpack_var(self.size, (0, 0))
        return pos, size
    
    def __contains__(self, point: Point) -> bool:
        """Accelerated implemention of point hit test in rect."""
        pos = _var.unpack_var(self.pos, (0, 0))
        size = _var.unpack_var(self.size, (0, 0))
        x, y = pos
        w, h = size
        return x < point[0] < x + w and y < point[1] < y + h

@_dataclass
class RoundRect(SingleShape):
    """Represents round-corner rectangles in Charmy.

    :param position: The position of the round-corner rectangle
    :param size: The size of the round-corner rectangle
    :param radius: Radius of the round corners or of each corner, in px
    """
    type: _typing.ClassVar[str] = "round_rect"

    pos: _var.VarOrVal[Point]
    size: _var.VarOrVal[Size]
    radius: _var.VarOrVal[int | tuple[int, int, int, int]]

    def __post_init__(self):
        """Init parent class."""
        super().__init__()

    @_reactive_caching.cached_property(["pos", "size", "radius"])
    def lines(self) -> list[LinePath]:
        pos = _var.unpack_var(self.pos, (0, 0))
        size = _var.unpack_var(self.size, (0, 0))
        radius_raw = _var.unpack_var(self.radius, (0, 0, 0, 0))
        if isinstance(radius_raw, int):
            radii = (radius_raw, radius_raw, radius_raw, radius_raw)
        else:
            radii = radius_raw
        return [
            Line([
                (pos[0] + radii[0], pos[1]), # top-left
                (pos[0] + size[0] - radii[1], pos[1]) # top-right
                ]), 
            CircleArc( # top-right corner
                (pos[0] + size[0] - radii[1], pos[1] + radii[1]), 
                radii[1], 0, 90
                ), 
            Line([
                (pos[0] + size[0], pos[1] + radii[1]), # right-top
                (pos[0] + size[0], 
                 pos[1] + size[1] - radii[2]) # right-bottom
                ]), 
            CircleArc( # bottom-right corner
                (pos[0] + size[0] - radii[2], 
                 pos[1] + size[1] - radii[2]), 
                 radii[2], 90, 180
                 ), 
            Line([
                (pos[0] + size[0] - radii[2], 
                 pos[1] + size[1]), # bottom-right
                (pos[0] + radii[3], pos[1] + size[1]) # bottom-left
                ]), 
            CircleArc( # bottom-left
                (pos[0] + radii[3], pos[1] + size[1] - radii[3]), 
                radii[3], 180, 270
                ), 
            Line([
                (pos[0], pos[1] + size[1] - radii[3]), # left-bottom
                (pos[0], pos[1] + radii[0]) # left-top
                ]), 
            CircleArc(
                (pos[0] + radii[0], pos[1] + radii[0]), 
                radii[0], 270, 360
                )
            ]

    @_reactive_caching.cached_property(["pos", "size"])
    def boundary(self) -> RectRange:
        """Bounding box of the Rounded rect."""
        pos = _var.unpack_var(self.pos, (0, 0))
        size = _var.unpack_var(self.size, (0, 0))
        return pos, size

# region ShapeGroup
class ShapeGroup(ShapeType):
    """Complicated shapes formed by a group of AnyShape."""
    type: _typing.ClassVar[str] = "shape_group"

    def __init__(self, shapes: _typing.Sequence[AnyShape | ShapeGroup]) -> None:
        """To express a composite shape."""
        super().__init__()
        self._shapes: _typing.Sequence[AnyShape] = []
        self.shapes = shapes

    @property
    def shapes(self) -> _typing.Sequence[AnyShape]:
        """Shapes that make up this shape group"""
        return self._shapes

    @shapes.setter
    def shapes(self, new: _typing.Sequence[AnyShape | ShapeGroup]) -> None:
        self._shapes = []
        for shape in new:
            if isinstance(shape, ShapeGroup):
                for subshape in shape.shapes:
                    self._shapes.append(subshape)
            else:
                self._shapes.append(shape)

    # @_reactive_caching.cached_property(["shapes"])
    @property
    def boundary(self) -> RectRange:
        """Rect range of a group of shape."""
        if len(self.shapes) == 0:
            return (0, 0), (0, 0)
        shape_boundaries = [shape.boundary for shape in self.shapes]
        xs = [
            *[pos[0] for pos, _ in shape_boundaries], 
            *[pos[0] + size[0] for pos, size in shape_boundaries], 
            ]
        ys = [
            *[pos[1] for pos, _ in shape_boundaries], 
            *[pos[1] + size[1] for pos, size in shape_boundaries], 
            ]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        return (min_x, min_y), (max_x - min_x, max_y - min_y)

    def __getitem__(self, item: int) -> AnyShape:
        return self.shapes[item]

    def __iter__(self) -> _typing.Iterator[AnyShape]:
        return iter(self.shapes)

    def __len__(self) -> int:
        return len(self.shapes)

    def __contains__(self, obj: Point | AnyShape) -> bool:
        if isinstance(obj, AnyShape):
            return obj in self.shapes
        elif isinstance(obj, tuple):
            return True in [obj in shape for shape in self.shapes]
        else:
            raise TypeError("Can only judge either a point or a shape is in a shape group")

# region Type aliases

# Type Point / Coords
Point: _typing.TypeAlias = tuple[int, int]
Size: _typing.TypeAlias = tuple[int, int]

# Type ShapeRange
RectRange: _typing.TypeAlias = tuple[Point, Size]

# Type LineJSON and ShapeJSON
LineJSON: _typing.TypeAlias = dict[str, _typing.Any]
ShapeJSON: _typing.TypeAlias = dict[str, _typing.Any]


# region SVG conversion

from ..utils.svg import shapes_from_svg_path as from_svg_path # Expose this

# endregion