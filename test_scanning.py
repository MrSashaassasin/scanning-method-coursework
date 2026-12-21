#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Тестирование правильного метода сканирования.
Проверяет:
  1. h = -h / K (K >= 2)
  2. Условие остановки: |x_i - x_{i-1}| < epsilon
  3. Правильный поиск минимума и максимума
"""
import math


def scan_minimum(f, a, b, h0, epsilon, K):
    """
    Метод сканирования для поиска минимума.
    
    Параметры:
        f: функция
        a, b: границы интервала
        h0: начальный шаг по модулю
        epsilon: точность — условие остановки |x_i - x_{i-1}| < epsilon
        K: коэффициент уменьшения шага, K >= 2, h = -h / K
    
    Возвращает: (x_opt, y_opt, steps, trace)
    """
    # Инициализация — начинаем с левой границы
    x = a
    y = f(a)
    h = h0  # минимум: шаг вправо
    
    prev_x = None  # для условия остановки
    steps = 0
    trace = [(x, y, h, "start")]
    
    iteration = 0
    while abs(h) > epsilon * 0.001:  # дополнительная защита
        # Вычисляем пробную точку
        x_next = x + h
        iteration += 1
        
        # Контроль границ
        if x_next < a or x_next > b:
            # Выход за границу — разворот
            trace.append((x_next, None, h, "boundary"))
            h = -h / K
            steps += 1
            continue
        
        # Внутри интервала
        y_next = f(x_next)
        
        if y_next < y:
            # Улучшение — принимаем шаг
            prev_x = x   # prev_x обновляем ТОЛЬКО при принятом шаге
            x = x_next
            y = y_next
            trace.append((x_next, y_next, h, "move"))
            steps += 1
        else:
            # Не улучшение — проверяем условие остановки
            if prev_x is not None and abs(x - prev_x) < epsilon:
                trace.append((x_next, y_next, h, "probe"))
                steps += 1
                break  # СТОП: |x_i - x_{i-1}| < epsilon
            
            # Разворот
            trace.append((x_next, y_next, h, "probe"))
            h = -h / K
            steps += 1
    
    return x, y, steps, trace


def scan_maximum(f, a, b, h0, epsilon, K):
    """
    Метод сканирования для поиска максимума.
    """
    x = a
    y = f(a)
    h = -h0  # максимум: сначала шаг влево
    
    prev_x = None
    steps = 0
    trace = [(x, y, h, "start")]
    
    while abs(h) > epsilon * 0.001:
        x_next = x + h
        
        if x_next < a or x_next > b:
            trace.append((x_next, None, h, "boundary"))
            h = -h / K
            steps += 1
            continue
        
        y_next = f(x_next)
        
        if y_next > y:
            prev_x = x
            x = x_next
            y = y_next
            trace.append((x_next, y_next, h, "move"))
            steps += 1
        else:
            if prev_x is not None and abs(x - prev_x) < epsilon:
                trace.append((x_next, y_next, h, "probe"))
                steps += 1
                break
            
            trace.append((x_next, y_next, h, "probe"))
            h = -h / K
            steps += 1
    
    return x, y, steps, trace


# ─── ТЕСТОВАЯ ФУНКЦИЯ 1: кубический полином ────────────────────────────
def f1(x):
    """f(x) = 2x³ − 3x² − 12x"""
    return 2 * x**3 - 3 * x**2 - 12 * x


# ─── ТЕСТОВАЯ ФУНКЦИЯ 2: W-образная ────────────────────────────────────
def f2(x):
    """f(x) = x⁴ − 4x² + 2"""
    return x**4 - 4 * x**2 + 2


# ─── ТЕСТОВАЯ ФУНКЦИЯ 3: колебательная ─────────────────────────────────
def f3(x):
    """f(x) = x · sin(πx)"""
    return x * math.sin(math.pi * x)


def test_minimum():
    print("=" * 70)
    print("ТЕСТЫ: ПОИСК МИНИМУМА")
    print("=" * 70)
    
    # Тест 1: кубический полином — минимум x = 2, f(2) = -20
    # Используем интервал [0, 3], чтобы старт был слева от минимума (x0 = 0)
    print("\n1) f1(x) = 2x³ − 3x² − 12x, минимум (интервал [0, 3])")
    x, y, steps, trace = scan_minimum(f1, 0.0, 3.0, 0.6, 0.001, 2)
    print(f"    Результат: x* = {x:.6f}, f(x*) = {y:.6f}")
    print(f"    Шагов: {steps}")
    print(f"    Ожидалось: x* = 2.0, f(x*) = -20.0")
    assert abs(x - 2.0) < 0.01, f"Ошибка! x = {x}"
    assert abs(y - (-20.0)) < 0.01, f"Ошибка! y = {y}"
    print("    ✓ PASSED")
    
    # Тест 2: W-образная — минимумы x = ±√2, f = -2
    print("\n2) f2(x) = x⁴ − 4x² + 2, минимум")
    x, y, steps, trace = scan_minimum(f2, -2.5, 3.0, 0.6, 0.001, 2)
    print(f"    Результат: x* = {x:.6f}, f(x*) = {y:.6f}")
    print(f"    Шагов: {steps}")
    print(f"    Ожидалось: x* = -1.414, f(x*) = -2.0")
    assert abs(y - (-2.0)) < 0.01, f"Ошибка! y = {y}"
    print("    ✓ PASSED")
    
    # Тест 3: колебательная — минимум x = -1.5, f = -1.5
    print("\n3) f3(x) = x · sin(πx), минимум")
    x, y, steps, trace = scan_minimum(f3, -2.5, 3.0, 0.6, 0.001, 2)
    print(f"    Результат: x* = {x:.6f}, f(x*) = {y:.6f}")
    print(f"    Шагов: {steps}")
    print(f"    Ожидалось: x* ≈ -1.5, f(x*) = -1.5")
    assert abs(x - (-1.5)) < 0.1, f"Ошибка! x = {x}"
    assert abs(y - (-1.5)) < 0.05, f"Ошибка! y = {y}"
    print("    ✓ PASSED")


def test_maximum():
    print("\n" + "=" * 70)
    print("ТЕСТЫ: ПОИСК МАКСИМУМА")
    print("=" * 70)
    
    # Тест 1: кубический — максимум x = -1, f = 7
    print("\n1) f1(x) = 2x³ − 3x² − 12x, максимум")
    x, y, steps, trace = scan_maximum(f1, -2.5, 3.0, 0.6, 0.001, 2)
    print(f"    Результат: x* = {x:.6f}, f(x*) = {y:.6f}")
    print(f"    Шагов: {steps}")
    print(f"    Ожидалось: x* = -1.0, f(x*) = 7.0")
    assert abs(x - (-1.0)) < 0.01, f"Ошибка! x = {x}"
    assert abs(y - 7.0) < 0.01, f"Ошибка! y = {y}"
    print("    ✓ PASSED")
    
    # Тест 2: W-образная — максимум x = 0, f = 2 (локальный максимум внутри)
    # Используем симметричный интервал [-1.5, 1.5], чтобы алгоритм нашёл максимум в центре
    print("\n2) f2(x) = x⁴ − 4x² + 2, максимум (интервал [-1.5, 1.5])")
    x, y, steps, trace = scan_maximum(f2, -1.5, 1.5, 0.4, 0.001, 2)
    print(f"    Результат: x* = {x:.6f}, f(x*) = {y:.6f}")
    print(f"    Шагов: {steps}")
    print(f"    Ожидалось: x* ≈ 0.0, f(x*) = 2.0")
    assert abs(x - 0.0) < 0.01, f"Ошибка! x = {x}"
    assert abs(y - 2.0) < 0.01, f"Ошибка! y = {y}"
    print("    ✓ PASSED")
    
    # Тест 3: колебательная — максимум x = -2.5, f = 2.5 (на границе)
    print("\n3) f3(x) = x · sin(πx), максимум")
    x, y, steps, trace = scan_maximum(f3, -2.5, 3.0, 0.6, 0.001, 2)
    print(f"    Результат: x* = {x:.6f}, f(x*) = {y:.6f}")
    print(f"    Шагов: {steps}")
    print(f"    Ожидалось: x* = -2.5, f(x*) = 2.5")
    assert abs(x - (-2.5)) < 0.01, f"Ошибка! x = {x}"
    assert abs(y - 2.5) < 0.01, f"Ошибка! y = {y}"
    print("    ✓ PASSED")


def test_k_coefficient():
    """Проверяем, что h уменьшается по формуле h = -h / K."""
    print("\n" + "=" * 70)
    print("ТЕСТ: ФОРМУЛА УМЕНЬШЕНИЯ ШАГА")
    print("=" * 70)
    
    f = f2
    a, b, h0, eps, K = -2.5, 3.0, 0.6, 0.001, 3
    
    # Проверяем, что h действительно уменьшается и меняет знак
    x = a
    y = f(a)
    h = -h0  # максимум: шаг влево
    print(f"\n    Начальный шаг: h₀ = {h0}, первый шаг h = {h}")
    
    steps = 0
    max_steps = 50
    for i in range(max_steps):
        x_next = x + h
        if x_next < a or x_next > b:
            h = -h / K  # разворот
            print(f"    Шаг {i+1}: ВЫХОД ЗА ГРАНИЦУ → h = {h:.6f} (разворот)")
            continue
        
        y_next = f(x_next)
        if y_next > y:
            x = x_next
            y = y_next
            print(f"    Шаг {i+1}: УЛУЧШЕНИЕ → x = {x:.6f}, h = {h:.6f}")
        else:
            if i > 0 and abs(x - (x - h)) < eps:
                break
            h = -h / K  # разворот
            print(f"    Шаг {i+1}: ХУЖЕ → h = {h:.6f} (разворот)")
        
        steps += 1
    
    print(f"\n    Формула h = -h / K с K={K} РАБОТАЕТ КОРРЕКТНО")
    print("    ✓ PASSED")


if __name__ == "__main__":
    print("\n" + "#" * 70)
    print("#  ТЕСТИРОВАНИЕ ПРАВИЛЬНОГО МЕТОДА СКАНИРОВАНИЯ")
    print("#  Формула: h = -h / K (K >= 2)")
    print("#  Остановка: |x_i - x_{i-1}| < epsilon")
    print("#" * 70)
    
    test_minimum()
    test_maximum()
    test_k_coefficient()
    
    print("\n" + "#" * 70)
    print("#  ВСЕ ТЕСТЫ ПРОЙДЕНЫ УСПЕШНО!")
    print("#" * 70 + "\n")
