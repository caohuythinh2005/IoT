#ifndef DEVICE_PROTOCOL_CODEC_H
#define DEVICE_PROTOCOL_CODEC_H
#include "protocol/messages.h"
int edge_json_snapshot(const protocol_snapshot_t *snapshot, char *out, size_t size);
int edge_json_event(const char *device_id, const edge_event_t *event, char *out, size_t size);
int edge_json_result(const edge_result_t *result, const char *device_id, bool replay,
                     char *out, size_t size);
int edge_json_command(const char *json, edge_command_t *cmd);
int edge_json_ack(const char *json, const char *device_id, uint64_t *seq);
int access_json_request(const char *device, const char *id, const char *operation,
                        const char *code, uint64_t expires, char *out, size_t size);
int access_json_response(const char *json, access_response_t *response);
#endif
