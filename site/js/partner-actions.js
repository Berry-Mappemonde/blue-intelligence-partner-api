// The read-only operations of the Blue Intelligence partner site, shared by the page and
// the bridge.
import { PartnerApi } from "./partner-api.js";

const POSITION = {
  lat: { type: "number", minimum: -90, maximum: 90, description: "Latitude in decimal degrees." },
  lon: { type: "number", minimum: -180, maximum: 180, description: "Longitude in decimal degrees." },
};

/**
 * Describes each read the assistant can run. All of them only read public data.
 */
export class PartnerActions {
  /**
   * The action definitions, without the bridge-only fields.
   *
   * :return: A list of action definitions.
   */
  static definitions() {
    return [
      {
        name: "find_marinas_near",
        description: "Find marinas and harbours (OpenStreetMap) near a position, nearest first, with name, website when known, position and distance in km. Many have no name in OpenStreetMap.",
        effect: "read",
        inputSchema: {
          type: "object",
          additionalProperties: false,
          required: ["lat", "lon"],
          properties: {
            ...POSITION,
            radius_km: { type: "number", minimum: 1, maximum: 200, description: "Search radius in km. Default 25." },
            limit: { type: "integer", minimum: 1, maximum: 100, description: "Most results. Default 20." },
          },
        },
        execute: (args) => PartnerApi.get("api/marinas/near", args),
      },
      {
        name: "find_ports_of_entry",
        description: "List the official ports of entry (customs and immigration) of a country, by its ISO 3166 two-letter code, or of one EEZ, by its Marine Regions mrgid. Each has its name, city, EEZ, whether it is validated, and source links.",
        effect: "read",
        inputSchema: {
          type: "object",
          additionalProperties: false,
          properties: {
            country: { type: "string", minLength: 2, maxLength: 2, description: "ISO 3166 two-letter code, such as FR or MQ." },
            mrgid: { type: "integer", description: "EEZ id from website_list_zones or website_find_eez_at." },
            limit: { type: "integer", minimum: 1, maximum: 500, description: "Most results. Default 100." },
          },
        },
        execute: (args) => PartnerApi.get("api/ports-of-entry", args),
      },
      {
        name: "find_ports_of_entry_near",
        description: "Find official ports of entry near a position, nearest first, with distance in km.",
        effect: "read",
        inputSchema: {
          type: "object",
          additionalProperties: false,
          required: ["lat", "lon"],
          properties: {
            ...POSITION,
            radius_km: { type: "number", minimum: 1, maximum: 500, description: "Search radius in km. Default 100." },
            limit: { type: "integer", minimum: 1, maximum: 100, description: "Most results. Default 20." },
          },
        },
        execute: (args) => PartnerApi.get("api/ports-of-entry/near", args),
      },
      {
        name: "list_zones",
        description: "List exclusive economic zones (Marine Regions v12) whose name, sovereign or ISO2 code contains a word, with mrgid, sovereign, area, bounding box and number of ports of entry.",
        effect: "read",
        inputSchema: {
          type: "object",
          additionalProperties: false,
          properties: {
            q: { type: "string", maxLength: 80, description: "A word to look for, such as Martinique or France." },
          },
        },
        execute: (args) => PartnerApi.get("api/zones", args),
      },
      {
        name: "find_eez_at",
        description: "Find the exclusive economic zone (Marine Regions v12) that contains a position, or say it is on the high seas.",
        effect: "read",
        inputSchema: { type: "object", additionalProperties: false, required: ["lat", "lon"], properties: { ...POSITION } },
        execute: (args) => PartnerApi.get("api/zones/at", args),
      },
    ];
  }
}
