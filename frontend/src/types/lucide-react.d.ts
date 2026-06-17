declare module "lucide-react" {
  import { FC, SVGProps } from "react";

  export type IconProps = SVGProps<SVGSVGElement> & {
    size?: number | string;
    color?: string;
    strokeWidth?: number | string;
    absoluteStrokeWidth?: boolean;
  };

  export const Activity: FC<IconProps>;
  export const BarChart3: FC<IconProps>;
  export const LayoutDashboard: FC<IconProps>;
  export const Menu: FC<IconProps>;
  export const Moon: FC<IconProps>;
  export const Search: FC<IconProps>;
  export const Sun: FC<IconProps>;
  export const Users: FC<IconProps>;
  export const X: FC<IconProps>;
}
