// The UI style rules for TSX (decisions Q4, Q6, Q10, Q24, Q28). SkellyCam holds this file in @skellycam/style (ADR-8YD2).
// Each app spreads it into its own eslint.config.js:
//   import uiStyle from '@skellycam/style/eslint.ui-style.mjs';
//   export default [...appConfig, ...uiStyle];
// Core ESLint rules only (no-restricted-syntax), with the typescript-eslint parser of the app.
// An app that needs an ignore (for example drawn flag icons) adds it in its own config.

const rawElements = [
  {
    selector: "JSXOpeningElement[name.name=/^(button|select|dialog)$/]",
    message: 'Use the shared component (ButtonSm, IconButton, the select of ui-components, the modal shell).',
  },
  {
    selector: "JSXOpeningElement[name.name='input'] JSXAttribute[name.name='type'][value.value='checkbox']",
    message: 'Use Checkbox or ToggleComponent.',
  },
  {
    selector: "JSXAttribute[name.name='role'][value.value=/^(dialog|switch)$/]",
    message: 'Use the modal shell or ToggleComponent.',
  },
  {
    selector: "JSXOpeningElement[name.name='svg']",
    message: 'Use an icon class: <span className="icon name-icon icon-size-16" />.',
  },
];

const literals = [
  {
    selector: "Literal[value=/^#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$/]",
    message: 'Use a colour token. A canvas reads the token from CSS when it starts.',
  },
  {
    selector: "Literal[value=/^(rgb|rgba|hsl|hsla)\\(/]",
    message: 'Use a colour token.',
  },
  {
    selector: "Property[key.name='zIndex'] > Literal",
    message: 'Use a z-index token in CSS.',
  },
  {
    selector: "MemberExpression[object.name='d3'][property.name=/^scheme/]",
    message: 'Use the --chart-camera-N tokens for series colours.',
  },
  {
    selector: "Literal[value=/var\\(--(gray|red|green|blue|warning|overlay)-\\d/]",
    message: 'Use a semantic token, not a ramp token.',
  },
];

const inlineStyle = {
  selector: "JSXAttribute[name.name='style'] > JSXExpressionContainer > ObjectExpression",
  message: 'Use a class or a utility. Keep inline only a value that changes at run time.',
};

export default [
  {
    files: ['src/**/*.tsx', 'src/**/*.ts'],
    rules: {
      'no-restricted-syntax': ['warn', ...rawElements, ...literals, inlineStyle],
      'no-restricted-imports': ['error', {patterns: [{group: ['@mui/*'], message: 'MUI was removed. Use ui-components.'}]}],
    },
  },
];
