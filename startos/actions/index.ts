import { FileHelper, utils } from "@start9labs/start-sdk";
import { readFile, rename, writeFile } from "fs/promises";
import { sdk } from "../sdk";

const file = sdk.volumes.main.subpath("./binding.json");
// Watch only the selection. Consuming the one-time password must not
// restart the dependency or expose the record to the dependency graph.
export const selectedBackend = FileHelper.string(file).read(
  (raw) => JSON.parse(raw).backend as "cln" | "lnd",
);

export async function binding() {
  const raw = await readFile(file, "utf8").catch((e) => {
    if (e.code !== "ENOENT") throw e;
    return "null";
  });
  return JSON.parse(raw) as null | {
    backend: "cln" | "lnd";
    node: string;
    host: string;
  };
}

const connect = sdk.Action.withInput(
  "connect",
  async () => ({
    name: "Connect XBT node",
    description: "Select one local service and generate a dashboard password.",
    warning:
      "Grants full wallet credentials and may generate a receiving address. Resets the dashboard password. Use only disposable test nodes.",
    allowedStatuses: "any",
    group: null,
    visibility: "enabled",
  }),
  async () =>
    sdk.InputSpec.of({
      manage: sdk.Value.toggle({
        name: "Enable wallet operations including spending",
        default: false,
      }),
      backend: sdk.Value.select({
        name: "Service",
        default: "cln",
        values: { cln: "Core Lightning (#blake)", lnd: "Lightning Fork (XBT)" },
      }),
      node: sdk.Value.text({
        name: "Lightning public key",
        required: true,
        default: null,
      }),
      host: sdk.Value.text({
        name: "Zeus HTTPS hostname including any nonstandard port",
        required: true,
        default: null,
        placeholder: "zeus-control.local",
      }),
    }),
  async () => {},
  async ({ effects, input }) => {
    const { backend, node } = input;
    const host = input.host.toLowerCase();
    if (
      !/^0[23][a-f0-9]{64}$/.test(node) ||
      !/^[a-z0-9][a-z0-9.-]*(?::[0-9]{1,5})?$/.test(host)
    )
      throw new Error("Check the node key and hostname.");
    const old = await binding();
    if (old && (old.node !== node || old.backend !== backend))
      throw new Error("Use a fresh Zeus volume for a different node.");
    const password = utils.getDefaultString({
      charset: "a-z,A-Z,0-9",
      len: 32,
    });
    await writeFile(
      file + ".tmp",
      JSON.stringify({ backend, node, host, password, manage: input.manage }),
      { mode: 0o600, flag: "wx" },
    );
    await rename(file + ".tmp", file);
    await effects.restart();
    return {
      version: "1",
      title: "Dashboard password",
      message: "Save this password before closing.",
      result: {
        type: "single",
        value: password,
        masked: true,
        copyable: true,
        qr: false,
        launchable: false,
      },
    };
  },
);
export const actions = sdk.Actions.of().addAction(connect);
