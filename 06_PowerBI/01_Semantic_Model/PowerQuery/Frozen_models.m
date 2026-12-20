let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_frozen_models.csv"), [Delimiter=",", Columns=6, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Model", type text}, {"Artifact", type text}, {"SHA256", type text}, {"FeatureOrder", type text}, {"SelectionUnchanged", type logical}}, "en-US")
in
    Typed
