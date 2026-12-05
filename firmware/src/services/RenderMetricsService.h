/*
 * duxman-led next
 * Licensed under the Apache License 2.0
 * File: firmware/src/services/RenderMetricsService.h
 * Version: 1.1.0
 * Ultima modificacion: 2026-12-02 14:28 +01:00
 * Funcion: declaracion del servicio de metricas del loop de render.
 * Ultimo cambio: T-13 (RF-28) toJson acepta la copia de showCount por salida.
 *
 * Servicio de metricas del loop de render.
 *
 * Uso desde renderTask:
 *   gRenderMetrics.frameBegin();
 *   // ... renderFrame() ...
 *   gRenderMetrics.frameEnd();
 *
 * Consulta desde cualquier tarea (control, API):
 *   String json = gRenderMetrics.toJson();
 *   gRenderMetrics.reset();
 *
 * Metricas expuestas:
 *   fps              – media de frames por segundo (ventana deslizante de 1 s)
 *   frameTimeAvgUs   – tiempo medio de render por frame (microsegundos)
 *   frameTimeMinUs   – minimo de render desde el ultimo reset
 *   frameTimeMaxUs   – maximo de render desde el ultimo reset
 *   frameCount       – total de frames desde boot
 *   heapFreeBytes    – heap libre actual
 *   heapMinFreeBytes – minimo heap libre desde boot
 *   renderStackWords – headroom de la tarea render (palabras FreeRTOS)
 *   uptimeMs         – tiempo desde boot (millis)
 *   showCount        – (T-13, RF-28) array uint32 por indice de salida con los
 *                      envios reales al bus desde el arranque o el ultimo reset.
 *                      No lo cuenta este servicio: lo cuenta LedDriver y quien
 *                      llama a toJson() pasa una copia (ver toJson()).
 *
 * Seguridad de hilos:
 *   frameBegin/frameEnd solo los llama el renderTask (core 1).
 *   toJson/reset los llama el controlTask (core 0).
 *   Los campos son volatile uint32_t; lectura escalar atomica en ESP32.
 *   Suficiente para metricas de diagnostico (no se requiere exactitud critica).
 *   showCount es estado del driver: el llamador lo copia con el mutex de
 *   CoreState tomado y suelta el mutex antes de serializar.
 */

#pragma once

#include <Arduino.h>

class RenderMetricsService {
public:
  RenderMetricsService() = default;

  // Llamar justo antes de renderFrame() desde renderTask.
  void frameBegin();

  // Llamar justo despues de renderFrame() desde renderTask.
  void frameEnd();

  // Resetea min/max/acumuladores de frametime.
  // No resetea frameCount ni uptimeMs.
  void reset();

  // Getters rápidos de rendimiento
  uint32_t fps() const { return fpsCurrent_; }
  uint32_t frameTimeAvgUs() const { return frameTimeAvgUs_; }
  uint32_t frameTimeMinUs() const { return frameTimeMinUs_; }
  uint32_t frameTimeMaxUs() const { return frameTimeMaxUs_; }
  uint32_t frameCount() const { return frameCount_; }
  uint32_t heapFreeBytes() const { return heapFreeBytes_; }

  // Devuelve un JSON con todas las metricas.
  // showCounts/showCountLen: copia de los contadores de envio por salida
  // (LedDriver::showCount), indice = salida. Se serializa como "showCount"
  // (array de enteros sin signo, showCountLen elementos; vacio si 0 o nullptr).
  // El servicio no depende del driver: la copia la hace el llamador con el
  // mutex de CoreState tomado (T-13).
  String toJson(const uint32_t *showCounts = nullptr, uint8_t showCountLen = 0) const;

private:
  // --- FPS (ventana de 1 s) -------------------------------------------------
  volatile uint32_t fpsCurrent_   = 0;   // FPS del ultimo segundo completo
  uint32_t          fpsCounter_   = 0;   // frames contados en la ventana actual
  uint32_t          fpsWindowMs_  = 0;   // inicio de la ventana actual

  // --- Frame timing ---------------------------------------------------------
  int64_t           frameBeginUs_ = 0;   // timestamp de frameBegin (us)

  volatile uint32_t frameTimeAvgUs_ = 0; // media acumulada (us)
  volatile uint32_t frameTimeMinUs_ = UINT32_MAX;
  volatile uint32_t frameTimeMaxUs_ = 0;
  uint64_t          frameTimeAccUs_ = 0; // acumulador para media

  // --- Contadores -----------------------------------------------------------
  volatile uint32_t frameCount_ = 0;     // total frames desde boot

  // --- Heap (muestreado cada kHeapSamplePeriod frames) ----------------------
  static constexpr uint8_t kHeapSamplePeriod = 60;
  uint8_t heapSampleCounter_ = 0;

  volatile uint32_t heapFreeBytes_    = 0;
  volatile uint32_t heapMinFreeBytes_ = UINT32_MAX;

  // --- Stack headroom -------------------------------------------------------
  volatile uint32_t renderStackWords_ = 0;
};

// Instancia global (definida en RenderMetricsService.cpp).
extern RenderMetricsService gRenderMetrics;
