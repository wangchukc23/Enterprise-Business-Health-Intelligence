let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_generalization.csv"), [Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Metric", type text}, {"ValidationSelected", type number}, {"ValidationBaseline", type number}, {"TestSelected", type number}, {"TestBaseline", type number}, {"TestMinusValidation", type number}, {"TestSelectedMinusBaseline", type number}}, "en-US")
in
    Typed
